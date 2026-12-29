#!/usr/bin/env python3
"""render_harness_matrix.py: Evidence-backed 5-stage cross-harness matrix generator & checker.

Reads commit-pinned JSON evidence files matching `evals/results/harness-*.json` and renders
an honest 5-stage matrix (`Documented | Installed | Discovered | Activated | Execution-Tested`).
With `--check`, fails if any evidence file claims `activated: true` or `execution_tested: true`
without a pinned `commit` SHA, `timestamp`, and non-empty `evidence_ref` / tool trace summary.

Never invents harness support: harnesses without evidence JSON print UNVERIFIED.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS_DIR = REPO_ROOT / "evals" / "results"
DEFAULT_DOC = REPO_ROOT / "docs" / "distribution" / "HARNESS_SUPPORT_MATRIX.md"
START_MARKER = "<!-- GENERATED_HARNESS_MATRIX:START -->"
END_MARKER = "<!-- GENERATED_HARNESS_MATRIX:END -->"
SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
KNOWN_HARNESSES = (
    "opencode",
    "antigravity-cli",
    "claude-code",
    "droid",
    "codex",
    "cursor",
    "gemini-cli",
    "github-copilot",
)


def _badge(val: Any) -> str:
    if val is True:
        return "PASS"
    if val == "blocked":
        return "BLOCKED"
    if val is False:
        return "FAIL"
    return "UNVERIFIED"


def validate_evidence_record(data: dict[str, Any], path: Path) -> list[str]:
    """Validate one harness evidence JSON record for non-fabricated claims."""
    errors: list[str] = []
    harness = data.get("harness")
    if not isinstance(harness, str) or not harness.strip():
        errors.append(f"{path.name}: missing `harness` string")
    commit = data.get("commit")
    timestamp = data.get("timestamp")
    claims_live = data.get("activated") is True or data.get("execution_tested") is True
    if claims_live:
        if not isinstance(commit, str) or not SHA_RE.match(commit.strip()):
            errors.append(f"{path.name}: live claim requires pinned 7-40 hex `commit` SHA")
        if not isinstance(timestamp, str) or not timestamp.strip():
            errors.append(f"{path.name}: live claim requires non-empty `timestamp`")
        if not isinstance(data.get("version"), str) or not str(data.get("version")).strip():
            errors.append(f"{path.name}: live claim requires host `version`")
        if not isinstance(data.get("evidence_summary"), str) or not str(data.get("evidence_summary")).strip():
            errors.append(f"{path.name}: live claim requires non-empty `evidence_summary`")
    return errors


def load_records(results_dir: Path) -> tuple[dict[str, tuple[Path, dict[str, Any]]], list[str]]:
    records: dict[str, tuple[Path, dict[str, Any]]] = {}
    errors: list[str] = []
    if not results_dir.is_dir():
        return records, errors
    for path in sorted(results_dir.glob("harness-*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path.name}: invalid JSON ({exc})")
            continue
        if not isinstance(data, dict):
            errors.append(f"{path.name}: root must be a JSON object")
            continue
        errors.extend(validate_evidence_record(data, path))
        harness = data.get("harness")
        if isinstance(harness, str) and harness.strip():
            records[harness.strip().lower()] = (path, data)
    return records, errors


def render_markdown(records: dict[str, tuple[Path, dict[str, Any]]]) -> str:
    names = list(KNOWN_HARNESSES) + sorted(k for k in records if k not in KNOWN_HARNESSES)
    lines = [
        "| Harness | Documented | Installed | Discovered | Activated | Execution-Tested | Evidence |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for name in names:
        entry = records.get(name)
        if entry is None:
            lines.append(f"| `{name}` | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | no `evals/results/harness-{name}.json` |")
            continue
        path, data = entry
        commit = str(data.get("commit", ""))[:7] or "unpinned"
        ver = str(data.get("version", "")) or "unknown"
        ev = f"`{path.name}` ({ver} @ `{commit}`)"
        lines.append(
            f"| `{name}` | {_badge(data.get('documented'))} | {_badge(data.get('installed'))} "
            f"| {_badge(data.get('discovered'))} | {_badge(data.get('activated'))} "
            f"| {_badge(data.get('execution_tested'))} | {ev} |"
        )
    return "\n".join(lines)


def sync_doc_matrix(doc_path: Path, table_md: str, *, write: bool = False) -> list[str]:
    """Validate or update the generated harness matrix block inside `doc_path`."""
    if not doc_path.is_file():
        return []
    text = doc_path.read_text(encoding="utf-8")
    if START_MARKER not in text or END_MARKER not in text:
        return []
    start_idx = text.index(START_MARKER) + len(START_MARKER)
    end_idx = text.index(END_MARKER)
    expected_block = "\n" + table_md + "\n"
    actual_block = text[start_idx:end_idx]
    if actual_block == expected_block:
        return []
    if write:
        updated = text[:start_idx] + expected_block + text[end_idx:]
        doc_path.write_text(updated, encoding="utf-8")
        return []
    return [f"{doc_path.name}: generated harness matrix block is out of sync with evals/results/harness-*.json (run --write-doc)"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render or validate evidence-backed harness support matrix.")
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--doc", type=Path, default=None, help="Markdown doc containing GENERATED_HARNESS_MATRIX markers (defaults to HARNESS_SUPPORT_MATRIX.md when using default --results-dir).")
    parser.add_argument("--write-doc", action="store_true", help="Update the generated matrix block inside --doc.")
    parser.add_argument("--check", action="store_true", help="Fail (exit 1) if any evidence JSON or doc block violates claim rules.")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary.")
    args = parser.parse_args(argv)

    records, errors = load_records(args.results_dir)
    table_md = render_markdown(records)
    doc_path = args.doc
    if doc_path is None and args.results_dir.resolve() == DEFAULT_RESULTS_DIR.resolve():
        doc_path = DEFAULT_DOC
    if (args.write_doc or args.check) and doc_path is not None:
        errors.extend(sync_doc_matrix(doc_path, table_md, write=args.write_doc))
    if args.json:
        payload = {
            "count": len(errors),
            "findings": [{"severity": "P1", "rule": "invalid-harness-evidence", "location": str(args.results_dir), "message": e} for e in errors],
            "harnesses": sorted(records.keys()),
        }
        print(json.dumps(payload, indent=2))
    else:
        print(table_md)
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
    return 1 if (args.check and errors) else 0


if __name__ == "__main__":
    sys.exit(main())
