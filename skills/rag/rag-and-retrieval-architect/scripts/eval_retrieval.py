#!/usr/bin/env python3
"""eval_retrieval.py: Zero-dependency retrieval metric & chunk hygiene evaluator.

Computes Recall@K, HitRate@K, MRR, NDCG@K, and cross-tenant ACL leak checks from
retrieval evaluation JSON, and audits JSON/JSONL chunk exports for empty, duplicate,
or metadata-incomplete chunks.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any


def load_records(path: Path) -> list[dict[str, Any]]:
    """Load either JSON (list or dict with items/queries/chunks) or JSONL."""
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    if path.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    data = json.loads(text)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("queries", "chunks", "items", "cases"):
            if isinstance(data.get(key), list):
                return data[key]
    raise ValueError(f"Unsupported JSON structure in {path}")


def evaluate_retrieval(cases: list[dict[str, Any]], k: int) -> dict[str, Any]:
    """Compute Recall@K, HitRate@K, MRR, NDCG@K, and tenant leak count."""
    if k <= 0:
        raise ValueError("--k must be >= 1")
    if not cases:
        raise ValueError("No evaluation cases supplied")

    recalls: list[float] = []
    hits: list[float] = []
    mrrs: list[float] = []
    ndcgs: list[float] = []
    tenant_leaks: list[dict[str, Any]] = []

    for idx, case in enumerate(cases, start=1):
        qid = str(case.get("id", f"q{idx}"))
        relevant = [str(x) for x in case.get("relevant_ids", [])]
        rel_set = set(relevant)
        retrieved = [str(x) for x in case.get("retrieved_ids", [])][:k]

        if rel_set:
            found = [doc_id for doc_id in retrieved if doc_id in rel_set]
            recalls.append(len(set(found)) / len(rel_set))
            hits.append(1.0 if found else 0.0)

            rr = 0.0
            for rank, doc_id in enumerate(retrieved, start=1):
                if doc_id in rel_set:
                    rr = 1.0 / rank
                    break
            mrrs.append(rr)

            dcg = sum(1.0 / math.log2(rank + 1) for rank, doc_id in enumerate(retrieved, start=1) if doc_id in rel_set)
            ideal_count = min(len(rel_set), k)
            idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_count + 1))
            ndcgs.append(dcg / idcg if idcg > 0 else 0.0)

        expected_tenant = case.get("tenant_id")
        ret_tenants = case.get("retrieved_tenants")
        if expected_tenant is not None and isinstance(ret_tenants, list):
            for rank, (doc_id, ret_tenant) in enumerate(zip(retrieved, ret_tenants[:k]), start=1):
                if ret_tenant != expected_tenant:
                    tenant_leaks.append({
                        "query_id": qid,
                        "rank": rank,
                        "doc_id": doc_id,
                        "expected_tenant": expected_tenant,
                        "observed_tenant": ret_tenant,
                    })

    count = len(recalls)
    return {
        "k": k,
        "evaluated_queries": count,
        "recall_at_k": round(sum(recalls) / count, 4) if count else 0.0,
        "hit_rate_at_k": round(sum(hits) / count, 4) if count else 0.0,
        "mrr": round(sum(mrrs) / count, 4) if count else 0.0,
        "ndcg_at_k": round(sum(ndcgs) / count, 4) if count else 0.0,
        "tenant_leak_count": len(tenant_leaks),
        "tenant_leaks": tenant_leaks,
    }


def audit_chunks(chunks: list[dict[str, Any]], min_chars: int, max_chars: int, require_tenant: bool) -> dict[str, Any]:
    """Audit chunk export for empty text, duplicates, bounds, and missing metadata."""
    findings: list[dict[str, Any]] = []
    seen_hashes: dict[str, str] = {}

    for idx, chunk in enumerate(chunks, start=1):
        cid = str(chunk.get("chunk_id") or chunk.get("id") or f"chunk#{idx}")
        text = str(chunk.get("text") or chunk.get("content") or "").strip()
        meta = chunk.get("metadata") if isinstance(chunk.get("metadata"), dict) else chunk

        if not text:
            findings.append({"severity": "P0", "rule": "empty-chunk", "chunk_id": cid, "message": "Chunk text is empty."})
            continue
        if len(text) < min_chars:
            findings.append({"severity": "P2", "rule": "tiny-chunk", "chunk_id": cid, "message": f"Length {len(text)} < {min_chars} chars."})
        if len(text) > max_chars:
            findings.append({"severity": "P1", "rule": "oversized-chunk", "chunk_id": cid, "message": f"Length {len(text)} > {max_chars} chars."})

        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if digest in seen_hashes:
            findings.append({"severity": "P2", "rule": "duplicate-chunk", "chunk_id": cid, "message": f"Exact duplicate of {seen_hashes[digest]}."})
        else:
            seen_hashes[digest] = cid

        if not meta.get("doc_id") and not meta.get("source") and not meta.get("source_uri"):
            findings.append({"severity": "P1", "rule": "missing-source", "chunk_id": cid, "message": "Missing doc_id/source/source_uri for citations and re-sync."})
        if require_tenant and not meta.get("tenant_id") and not meta.get("acl_principals"):
            findings.append({"severity": "P0", "rule": "missing-tenant-acl", "chunk_id": cid, "message": "Missing tenant_id or acl_principals metadata for pre-filtering."})

    return {"chunk_count": len(chunks), "count": len(findings), "finding_count": len(findings), "findings": findings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate retrieval metrics and audit RAG chunk exports.")
    parser.add_argument("--eval", type=Path, help="Path to retrieval eval JSON/JSONL.")
    parser.add_argument("--corpus", type=Path, help="Path to exported chunks JSON/JSONL.")
    parser.add_argument("--k", type=int, default=5, help="Top-K cutoff for retrieval metrics (default: 5).")
    parser.add_argument("--min-recall", type=float, default=0.0, help="Fail with exit 1 if Recall@K is below threshold.")
    parser.add_argument("--min-chars", type=int, default=30, help="Minimum expected chunk length (default: 30).")
    parser.add_argument("--max-chars", type=int, default=6000, help="Maximum expected chunk length (default: 6000).")
    parser.add_argument("--require-tenant", action="store_true", help="Flag chunks lacking tenant_id or acl_principals as P0.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.eval and not args.corpus:
        parser.error("Provide --eval and/or --corpus.")

    report: dict[str, Any] = {}
    has_blocker = False

    if args.eval:
        if not args.eval.is_file():
            print(f"ERROR: Eval file not found: {args.eval}", file=sys.stderr)
            return 2
        ev = evaluate_retrieval(load_records(args.eval), args.k)
        report["retrieval"] = ev
        if ev["tenant_leak_count"] > 0 or ev["recall_at_k"] < args.min_recall:
            has_blocker = True

    if args.corpus:
        if not args.corpus.is_file():
            print(f"ERROR: Corpus file not found: {args.corpus}", file=sys.stderr)
            return 2
        corp = audit_chunks(load_records(args.corpus), args.min_chars, args.max_chars, args.require_tenant)
        report["corpus"] = corp
        if any(f["severity"] in {"P0", "P1"} for f in corp["findings"]):
            has_blocker = True

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if "retrieval" in report:
            r = report["retrieval"]
            print(
                f"Retrieval@{r['k']}: Recall={r['recall_at_k']:.3f} HitRate={r['hit_rate_at_k']:.3f} "
                f"MRR={r['mrr']:.3f} NDCG={r['ndcg_at_k']:.3f} TenantLeaks={r['tenant_leak_count']}"
            )
        if "corpus" in report:
            c = report["corpus"]
            print(f"Chunk Audit: {c['chunk_count']} chunk(s), {c['finding_count']} finding(s)")
            for f in c["findings"]:
                print(f"[{f['severity']}] ({f['rule']}) {f['chunk_id']} -- {f['message']}")

    return 1 if has_blocker else 0


if __name__ == "__main__":
    sys.exit(main())
