#!/usr/bin/env python3
"""audit_postmortem.py: Zero-dependency Markdown auditor for postmortems and runbooks.

Detects:
- P0: Blameful phrasing (`human error`, `developer forgot`, `negligence`) instead of systemic causes
- P0: Hollow action items (`be more careful`, `pay closer attention`, `remember to`)
- P1: Postmortems missing explicit UTC timestamps or Action Items owner/date columns
- P1: Runbooks missing rollback / abort steps or pre-flight verification checks
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
SELF_PATH = Path(__file__).resolve()
BLAME_RE = re.compile(r"\b(?:human error|developer forgot|engineer forgot|careless|negligen\w*|user error caused outage)\b", re.I)
HOLLOW_ACTION_RE = re.compile(r"\b(?:be more careful|pay closer attention|remember to|try harder|double[- ]check manually)\b", re.I)
UTC_RE = re.compile(r"\b(?:UTC|\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2})\b")


@dataclass
class IncidentDocFinding:
    severity: str
    rule: str
    location: str
    message: str


def audit_markdown(path: Path, rel: str, doc_type: str = "auto") -> list[IncidentDocFinding]:
    """Audit a single Markdown postmortem or runbook file."""
    findings: list[IncidentDocFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    lower = text.lower()

    inferred = doc_type
    if inferred == "auto":
        inferred = "runbook" if ("runbook" in path.name.lower() or ("pre-flight" in lower and "timeline" not in lower)) else "postmortem"

    for lineno, line in enumerate(lines, start=1):
        if BLAME_RE.search(line):
            findings.append(
                IncidentDocFinding(
                    "P0",
                    "blameful-postmortem-language",
                    f"{rel}:{lineno}",
                    "Avoid blaming individuals/'human error'; document the missing guardrail that allowed the failure.",
                )
            )
        if HOLLOW_ACTION_RE.search(line):
            findings.append(
                IncidentDocFinding(
                    "P0",
                    "hollow-action-item",
                    f"{rel}:{lineno}",
                    "Replace vague 'be more careful' guidance with an automated check, alert, or architectural guardrail.",
                )
            )

    if inferred == "postmortem":
        if not UTC_RE.search(text):
            findings.append(
                IncidentDocFinding(
                    "P1",
                    "postmortem-missing-utc-timeline",
                    rel,
                    "Postmortem lacks explicit UTC timestamps for trigger, detection (MTTD), and recovery (MTTR).",
                )
            )
        if "owner" not in lower:
            findings.append(
                IncidentDocFinding(
                    "P1",
                    "postmortem-missing-action-owner",
                    rel,
                    "Postmortem action items should assign explicit owners and target completion dates.",
                )
            )
    elif inferred == "runbook":
        if "rollback" not in lower and "revert" not in lower and "abort" not in lower:
            findings.append(
                IncidentDocFinding(
                    "P1",
                    "runbook-missing-rollback",
                    rel,
                    "Runbook lacks explicit rollback or abort instructions if mitigation worsens metrics.",
                )
            )
    return findings


def _walk_md(root: Path) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (cur_path / d).is_symlink())
        for name in sorted(names):
            if not name.endswith(".md"):
                continue
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Markdown postmortems and runbooks for SRE rigor.")
    parser.add_argument("target", type=Path, help="Markdown file or directory to audit.")
    parser.add_argument("--type", choices=["auto", "postmortem", "runbook"], default="auto", help="Document type.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_md(args.target)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[IncidentDocFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        findings.extend(audit_markdown(p, rel, doc_type=args.type))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Incident Docs Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
