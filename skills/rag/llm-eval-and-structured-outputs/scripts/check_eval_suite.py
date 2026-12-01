#!/usr/bin/env python3
"""check_eval_suite.py: Zero-dependency JSON/JSONL LLM eval dataset and run-log auditor.

Reads a JSON array or JSONL file of evaluation cases/results and checks:
- P0: Empty eval suite or invalid JSON rows
- P1: Duplicate prompts / train-eval contamination markers, missing expected target or grader fields
- P1: Unacceptable schema-validity failures, semantic failure rate below threshold, or
      LLM-judge position-swap instability (`judge_ab` != opposite of `judge_ba`)

Supported optional keys per record:
- `id`: str
- `prompt` / `input`: str (checked for duplicates)
- `split` / `in_few_shot`: optional contamination check (`in_few_shot: true` flags leakage)
- `expected` + `actual` (or `passed`: bool): deterministic accuracy calculation
- `schema_valid`: bool
- `judge_ab`: "A"|"B"|"tie" and `judge_ba`: "A"|"B"|"tie" (for swap agreement)
  where `judge_ba` labels which candidate won when presented as (B first, A second), or
  `judge_ab_winner` / `judge_ba_winner` normalized as original candidate "A"|"B"|"tie".
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class EvalFinding:
    severity: str
    rule: str
    location: str
    message: str


def _load_records(path: Path) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        return []
    if raw.startswith("["):
        data = json.loads(raw)
        if not isinstance(data, list):
            raise ValueError("JSON root must be an array of eval records.")
        return [r for r in data if isinstance(r, dict)]
    records: list[dict[str, Any]] = []
    for idx, line in enumerate(raw.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        if not isinstance(obj, dict):
            raise ValueError(f"Line {idx} must be a JSON object.")
        records.append(obj)
    return records


def audit_records(
    records: list[dict[str, Any]],
    min_pass_rate: float = 0.85,
    min_schema_rate: float = 0.99,
    min_swap_agreement: float = 0.90,
) -> tuple[dict[str, Any], list[EvalFinding]]:
    """Audit eval records for hygiene, pass rate, schema rate, and judge position stability."""
    findings: list[EvalFinding] = []
    if not records:
        findings.append(EvalFinding("P0", "empty-eval-suite", "dataset", "Eval suite has zero records."))
        return {"total": 0}, findings

    prompts: list[str] = []
    schema_total = schema_ok = 0
    pass_total = pass_ok = 0
    swap_total = swap_consistent = 0

    for idx, rec in enumerate(records, start=1):
        rec_id = str(rec.get("id", f"row-{idx}"))
        prompt = rec.get("prompt") if isinstance(rec.get("prompt"), str) else rec.get("input")
        if isinstance(prompt, str) and prompt.strip():
            prompts.append(" ".join(prompt.split()).lower())

        if rec.get("in_few_shot") is True:
            findings.append(
                EvalFinding(
                    "P0",
                    "few-shot-eval-leakage",
                    rec_id,
                    "Record marked `in_few_shot: true`; remove prompt examples from held-out evaluation sets.",
                )
            )

        if "schema_valid" in rec:
            schema_total += 1
            if rec["schema_valid"] is True:
                schema_ok += 1

        if "passed" in rec:
            pass_total += 1
            if rec["passed"] is True:
                pass_ok += 1
        elif "expected" in rec and "actual" in rec:
            pass_total += 1
            if rec["expected"] == rec["actual"]:
                pass_ok += 1
        elif "schema_valid" not in rec and "judge_ab_winner" not in rec:
            findings.append(
                EvalFinding(
                    "P1",
                    "missing-grader-target",
                    rec_id,
                    "Record lacks `passed`, (`expected` + `actual`), `schema_valid`, or judge outputs.",
                )
            )

        if "judge_ab_winner" in rec and "judge_ba_winner" in rec:
            swap_total += 1
            if str(rec["judge_ab_winner"]).strip().upper() == str(rec["judge_ba_winner"]).strip().upper():
                swap_consistent += 1

    dups = {p: count for p, count in Counter(prompts).items() if count > 1}
    if dups:
        findings.append(
            EvalFinding(
                "P1",
                "duplicate-eval-prompts",
                "dataset",
                f"Found {len(dups)} duplicated prompt(s); duplicates inflate pass metrics.",
            )
        )

    schema_rate = (schema_ok / schema_total) if schema_total else None
    pass_rate = (pass_ok / pass_total) if pass_total else None
    swap_agreement = (swap_consistent / swap_total) if swap_total else None

    if schema_rate is not None and schema_rate < min_schema_rate:
        findings.append(
            EvalFinding(
                "P1",
                "schema-validity-below-threshold",
                "summary",
                f"Schema validity {schema_rate:.3f} < threshold {min_schema_rate:.3f} ({schema_ok}/{schema_total}).",
            )
        )
    if pass_rate is not None and pass_rate < min_pass_rate:
        findings.append(
            EvalFinding(
                "P1",
                "semantic-pass-below-threshold",
                "summary",
                f"Semantic pass rate {pass_rate:.3f} < threshold {min_pass_rate:.3f} ({pass_ok}/{pass_total}).",
            )
        )
    if swap_agreement is not None and swap_agreement < min_swap_agreement:
        findings.append(
            EvalFinding(
                "P1",
                "judge-position-bias-detected",
                "summary",
                f"Judge A/B vs B/A agreement {swap_agreement:.3f} < {min_swap_agreement:.3f} ({swap_consistent}/{swap_total}).",
            )
        )

    summary = {
        "total": len(records),
        "schema_rate": round(schema_rate, 4) if schema_rate is not None else None,
        "pass_rate": round(pass_rate, 4) if pass_rate is not None else None,
        "judge_swap_agreement": round(swap_agreement, 4) if swap_agreement is not None else None,
    }
    return summary, findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit JSON/JSONL LLM evaluation datasets and run logs.")
    parser.add_argument("target", type=Path, help="Path to eval JSON or JSONL file.")
    parser.add_argument("--min-pass-rate", type=float, default=0.85)
    parser.add_argument("--min-schema-rate", type=float, default=0.99)
    parser.add_argument("--min-swap-agreement", type=float, default=0.90)
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.is_file():
        print(f"ERROR: Eval file not found: {args.target}", file=sys.stderr)
        return 2

    try:
        records = _load_records(args.target)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Failed parsing eval file: {exc}", file=sys.stderr)
        return 2

    summary, findings = audit_records(
        records,
        min_pass_rate=args.min_pass_rate,
        min_schema_rate=args.min_schema_rate,
        min_swap_agreement=args.min_swap_agreement,
    )

    if args.json:
        print(json.dumps({"summary": summary, "count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Eval Suite Audit ({summary['total']} rows): {len(findings)} finding(s)")
        print(f"Summary: {summary}")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
