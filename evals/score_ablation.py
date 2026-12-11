#!/usr/bin/env python3
"""score_ablation.py: Validate evals/cases.jsonl coverage & score baseline vs with-skill runs.

Offline mode (no API calls):
  python3 evals/score_ablation.py

Paired ablation scoring mode (after running any LLM/agent with and without skills):
  python3 evals/score_ablation.py --baseline baseline.jsonl --with-skill with_skill.jsonl --json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
DEFAULT_CASES = ROOT / "evals" / "cases.jsonl"
ALLOWED_CATEGORIES = {"ui-ux", "web", "rag", "backend", "security", "engineering"}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read non-empty lines from a JSONL file into validated dict records."""
    rows: list[dict[str, Any]] = []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        obj = json.loads(line)
        if not isinstance(obj, dict):
            raise ValueError(f"{path.name}:{lineno} must be a JSON object.")
        rows.append(obj)
    return rows


def validate_cases(cases_path: Path = DEFAULT_CASES) -> tuple[list[dict[str, Any]], list[str]]:
    """Verify eval cases cover every repository skill cleanly without duplicates or schema holes."""
    errors: list[str] = []
    if not cases_path.is_file():
        return [], [f"Missing cases file: {cases_path}"]

    cases = load_jsonl(cases_path)
    if not cases:
        return [], [f"Cases file is empty: {cases_path}"]

    discovered = {p.parent.name: p.parent.parent.name for p in SKILLS_DIR.rglob("SKILL.md")}
    seen_ids: set[str] = set()
    seen_prompts: set[str] = set()
    covered_skills: list[str] = []

    for idx, row in enumerate(cases, start=1):
        cid = row.get("id")
        cat = row.get("category")
        skill = row.get("expected_skill")
        prompt = row.get("prompt")
        must = row.get("must_satisfy")

        if not isinstance(cid, str) or not cid.strip():
            errors.append(f"Row {idx}: missing non-empty `id`")
        elif cid in seen_ids:
            errors.append(f"Row {idx}: duplicate `id` `{cid}`")
        else:
            seen_ids.add(cid)

        if cat not in ALLOWED_CATEGORIES:
            errors.append(f"{cid or idx}: invalid `category` `{cat}`")

        if not isinstance(skill, str) or skill not in discovered:
            errors.append(f"{cid or idx}: `expected_skill` `{skill}` does not exist under skills/")
        else:
            if discovered[skill] != cat:
                errors.append(f"{cid or idx}: category mismatch (`{cat}` vs `{discovered[skill]}` for `{skill}`)")
            covered_skills.append(skill)

        if not isinstance(prompt, str) or len(prompt.strip()) < 15:
            errors.append(f"{cid or idx}: missing realistic `prompt`")
        else:
            norm = " ".join(prompt.split()).lower()
            if norm in seen_prompts:
                errors.append(f"{cid or idx}: duplicate `prompt`")
            seen_prompts.add(norm)

        if not isinstance(must, list) or len(must) < 3:
            errors.append(f"{cid or idx}: `must_satisfy` must list at least 3 concrete checks")

    missing_skills = sorted(set(discovered) - set(covered_skills))
    for ms in missing_skills:
        errors.append(f"Skill `{ms}` lacks a benchmark case in {cases_path.name}")

    dup_skills = [s for s, c in Counter(covered_skills).items() if c > 1]
    if dup_skills:
        # Allowed if expanding multi-case coverage; warn only on missing coverage above.
        pass

    return cases, errors


def score_ablation(cases: list[dict[str, Any]], baseline_rows: list[dict[str, Any]], skill_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare baseline vs with-skill pass/fail results keyed by case id."""
    case_ids = {c["id"] for c in cases}
    def index(rows: list[dict[str, Any]], label: str) -> dict[str, bool]:
        results: dict[str, bool] = {}
        for number, row in enumerate(rows, 1):
            cid = row.get("id")
            if not isinstance(cid, str) or cid not in case_ids:
                raise ValueError(f"{label} row {number}: missing or unknown case ID {cid!r}.")
            if cid in results:
                raise ValueError(f"{label} row {number}: duplicate case ID {cid!r}.")
            passed = row.get("passed")
            if not isinstance(passed, bool):
                raise ValueError(f"{label} row {number}: 'passed' must be a JSON boolean for {cid!r}.")
            results[cid] = passed
        return results

    base_map = index(baseline_rows, "baseline")
    skill_map = index(skill_rows, "with-skill")
    if base_map.keys() != skill_map.keys():
        raise ValueError(
            f"Result case IDs must match; baseline-only: {sorted(base_map.keys() - skill_map.keys())}; "
            f"with-skill-only: {sorted(skill_map.keys() - base_map.keys())}."
        )
    shared = sorted(base_map)
    if not shared:
        raise ValueError("No paired results supplied.")

    base_pass = sum(1 for cid in shared if base_map[cid])
    skill_pass = sum(1 for cid in shared if skill_map[cid])
    improved = [cid for cid in shared if not base_map[cid] and skill_map[cid]]
    regressed = [cid for cid in shared if base_map[cid] and not skill_map[cid]]

    return {
        "evaluated_cases": len(shared),
        "catalog_cases": len(case_ids),
        "baseline_pass": base_pass,
        "baseline_rate": round(base_pass / len(shared), 4),
        "with_skill_pass": skill_pass,
        "with_skill_rate": round(skill_pass / len(shared), 4),
        "delta_points": round(((skill_pass - base_pass) / len(shared)) * 100, 2),
        "improved_ids": improved,
        "regressed_ids": regressed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate evals/cases.jsonl and score paired skill ablation logs.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES, help="Path to cases.jsonl")
    parser.add_argument("--baseline", type=Path, help="Optional baseline run JSONL ({id, passed}).")
    parser.add_argument("--with-skill", type=Path, help="Optional with-skill run JSONL ({id, passed}).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    cases, errors = validate_cases(args.cases)
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    ablation: dict[str, Any] | None = None
    if args.baseline or args.with_skill:
        if not (args.baseline and args.with_skill):
            print("ERROR: Provide both --baseline and --with-skill together.", file=sys.stderr)
            return 2
        if not args.baseline.is_file() or not args.with_skill.is_file():
            print("ERROR: Baseline or with-skill JSONL file not found.", file=sys.stderr)
            return 2
        try:
            ablation = score_ablation(cases, load_jsonl(args.baseline), load_jsonl(args.with_skill))
        except (OSError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

    if args.json:
        payload: dict[str, Any] = {"valid_cases": len(cases), "errors": []}
        if ablation is not None:
            payload["ablation"] = ablation
        print(json.dumps(payload, indent=2))
    else:
        print(f"PASS: Validated {len(cases)} benchmark case(s) covering 100% of skills.")
        if ablation is not None:
            print(f"Ablation Summary: {ablation}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
