#!/usr/bin/env python3
"""analyze_otel_traces.py: Pure-stdlib distributed trace critical-path & skew analyzer.

Accepts:
  - {"spans": [{"span_id", "parent_id", "service", "operation", "start_ms", "end_ms", "status"?}]}
  - Jaeger-style {"data": [{"spans": [{"spanID", "operationName", "startTime", "duration", "references"?}]}]}

Zero third-party imports, zero network, zero dynamic code execution.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def _normalize_spans(raw: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(raw.get("spans"), list):
        return [
            {
                "id": str(s["span_id"]),
                "parent": str(s["parent_id"]) if s.get("parent_id") else None,
                "service": str(s.get("service", "svc")),
                "op": str(s.get("operation", "op")),
                "start": float(s["start_ms"]),
                "end": float(s["end_ms"]),
                "status": str(s.get("status", "OK")).upper(),
                "async": bool(s.get("async", False)),
            }
            for s in raw["spans"]
            if isinstance(s, dict)
        ]
    if isinstance(raw.get("data"), list) and raw["data"] and isinstance(raw["data"][0].get("spans"), list):
        procs = raw["data"][0].get("processes", {})
        out: list[dict[str, Any]] = []
        for s in raw["data"][0]["spans"]:
            pid = None
            for ref in s.get("references", []):
                if ref.get("refType") == "CHILD_OF":
                    pid = str(ref.get("spanID"))
                    break
            svc = procs.get(s.get("processID", ""), {}).get("serviceName", "svc")
            start_ms = float(s.get("startTime", 0)) / 1000.0
            dur_ms = float(s.get("duration", 0)) / 1000.0
            out.append({
                "id": str(s["spanID"]),
                "parent": pid,
                "service": str(svc),
                "op": str(s.get("operationName", "op")),
                "start": start_ms,
                "end": start_ms + dur_ms,
                "status": "OK",
                "async": False,
            })
        return out
    raise ValueError("Unsupported trace JSON schema (expected 'spans' or Jaeger 'data[0].spans')")


def _merge_len(intervals: list[tuple[float, float]]) -> float:
    if not intervals:
        return 0.0
    ordered = sorted(intervals)
    cur_s, cur_e = ordered[0]
    acc = 0.0
    for s, e in ordered[1:]:
        if s <= cur_e:
            cur_e = max(cur_e, e)
        else:
            acc += max(0.0, cur_e - cur_s)
            cur_s, cur_e = s, e
    return acc + max(0.0, cur_e - cur_s)


def analyze_trace(raw: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    spans = _normalize_spans(raw)
    if not spans:
        raise ValueError("Trace contains zero spans")
    by_id = {s["id"]: s for s in spans}
    children: dict[str, list[dict[str, Any]]] = defaultdict(list)
    roots: list[dict[str, Any]] = []
    for s in spans:
        if s["parent"] and s["parent"] in by_id:
            children[s["parent"]].append(s)
        else:
            roots.append(s)
    root = roots[0] if roots else spans[0]
    findings: list[Finding] = []
    self_times: list[dict[str, Any]] = []

    for s in spans:
        kids = [k for k in children.get(s["id"], []) if not k["async"]]
        for k in kids:
            if k["start"] < s["start"]:
                findings.append(Finding("P1", "clock-skew-detected", f"{s['id']}->{k['id']}", f"Child '{k['service']}:{k['op']}' starts before parent ({k['start']} < {s['start']} ms)."))
        dur = max(0.0, s["end"] - s["start"])
        child_union = _merge_len([(k["start"], k["end"]) for k in kids if k["end"] >= k["start"]])
        self_ms = max(0.0, dur - child_union)
        self_times.append({"span": f"{s['service']}:{s['op']}", "id": s["id"], "self_ms": round(self_ms, 2), "total_ms": round(dur, 2)})

        by_op: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for k in kids:
            by_op[f"{k['service']}:{k['op']}"].append(k)
        for op_key, grp in sorted(by_op.items()):
            grp.sort(key=lambda item: item["start"])
            if len(grp) >= 5:
                seq_pairs = sum(1 for i in range(len(grp) - 1) if grp[i + 1]["start"] >= grp[i]["end"])
                if seq_pairs >= 4:
                    findings.append(Finding("P1", "n-plus-one-waterfall", f"{s['id']}:{op_key}", f"{len(grp)} sequential sibling calls to '{op_key}' (batch or fan out)."))
            errs = sum(1 for item in grp if item["status"] in {"ERROR", "ERR", "FAILED"})
            if errs >= 3:
                findings.append(Finding("P1", "retry-storm-detected", f"{s['id']}:{op_key}", f"{errs} failed sibling calls to '{op_key}' suggest retry amplification."))

    # Backward critical-path walk from root
    crit: list[str] = []
    cur = root
    seen: set[str] = set()
    while cur and cur["id"] not in seen:
        seen.add(cur["id"])
        crit.append(f"{cur['service']}:{cur['op']}({round(cur['end'] - cur['start'], 1)}ms)")
        sync_kids = [k for k in children.get(cur["id"], []) if not k["async"] and k["end"] <= cur["end"] + 1.0]
        if not sync_kids:
            break
        cur = max(sync_kids, key=lambda k: k["end"])

    self_times.sort(key=lambda x: x["self_ms"], reverse=True)
    return findings, {
        "span_count": len(spans),
        "root_duration_ms": round(root["end"] - root["start"], 2),
        "critical_path": crit,
        "top_self_time": self_times[:5],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Distributed trace critical-path & clock-skew analyzer.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.input.is_file() or args.input.is_symlink():
        print(f"Error: trace file not found or symlink: {args.input}", file=sys.stderr)
        return 2
    try:
        raw = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("Root JSON must be an object")
        findings, summary = analyze_trace(raw)
    except (ValueError, json.JSONDecodeError, KeyError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}, indent=2))
    else:
        print(f"Trace Critical Path ({summary['root_duration_ms']}ms): {' -> '.join(summary['critical_path'])}")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
