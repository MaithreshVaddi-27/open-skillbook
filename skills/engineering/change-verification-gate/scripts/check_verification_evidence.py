#!/usr/bin/env python3
"""check_verification_evidence.py: Audit a verification report for snapshot-matched evidence.

Checks each report file (.md/.txt/.json) for the evidence a readiness verdict needs:
- P0: No snapshot pin (commit/SHA/staged/working-tree/diff) — verdict cannot be tied to reviewed code
- P1: No executed commands visible — claims are not backed by runs
- P1: No outcomes (pass/fail/exit codes) — results are not recorded
- P1: No verdict (PASS/FAIL/CONDITIONAL/BLOCKED) — gate did not decide
- P2: No UNVERIFIED/BLOCKED declaration — unrun checks are silently treated as passing
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
REPORT_EXTS = {".md", ".txt", ".json"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

SNAPSHOT_RE = re.compile(r"\b(?:commit|sha\b|staged|working[\s-]*tree|diff|snapshot|HEAD\b|PR #?\d+)", re.I)
COMMAND_RE = re.compile(r"```|\bran\b|\brun:|command:|\$\s+\w", re.I)
OUTCOME_RE = re.compile(r"\bpass(?:ed)?\b|\bfail(?:ed|ure)?\b|exit\s*(?:code\s*)?\d+|✓|✗|OK\b", re.I)
VERDICT_RE = re.compile(r"\b(?:PASS|FAIL|CONDITIONAL|BLOCKED)\b")
UNVERIFIED_RE = re.compile(r"unverified|blocked|not run|manual(?:ly)?\s+(?:check|verif)|UNTESTED", re.I)


@dataclass
class EvidenceFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[EvidenceFinding]:
    """Check one report file for required snapshot-matched evidence markers."""
    findings: list[EvidenceFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    rel = path.relative_to(root).as_posix() if path != root else path.name

    def add(severity: str, rule: str, message: str) -> None:
        findings.append(EvidenceFinding(severity, rule, rel, message))

    if not SNAPSHOT_RE.search(text):
        add("P0", "missing-snapshot-pin", "Report never pins the reviewed snapshot (commit/SHA, staged diff, or working tree); a verdict without a snapshot proves nothing about the code under review.")
    if not COMMAND_RE.search(text):
        add("P1", "missing-executed-commands", "Report shows no executed commands; list the exact commands that were run so claims are reproducible.")
    if not OUTCOME_RE.search(text):
        add("P1", "missing-outcomes", "Report records no outcomes (pass/fail or exit codes); record each command's result, not just that it ran.")
    if not VERDICT_RE.search(text):
        add("P1", "missing-verdict", "Report reaches no verdict (PASS / FAIL / CONDITIONAL / BLOCKED); the gate must decide.")
    if not UNVERIFIED_RE.search(text):
        add("P2", "missing-unverified-declaration", "Report never declares unverified/blocked checks; list what was not run as UNVERIFIED instead of implying full coverage.")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check verification report(s) for snapshot-matched evidence.")
    parser.add_argument("target", type=Path, help="Report file or directory of reports to check.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else sorted(args.target.rglob("*"))
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[EvidenceFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in REPORT_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Verification Evidence Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
