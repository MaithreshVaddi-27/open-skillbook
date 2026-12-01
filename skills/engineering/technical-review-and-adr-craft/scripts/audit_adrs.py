#!/usr/bin/env python3
"""audit_adrs.py: Zero-dependency Architecture Decision Record (ADR) auditor.

Scans a directory (e.g. `docs/adr/`) or single ADR Markdown file (`NNNN-slug.md`) for:
- P0: Missing required ADR sections (`Context`, `Decision`, `Consequences`) or missing `Status`
- P1: Duplicate ADR numeric prefixes (`0003-*.md` collision)
- P1: Missing `Alternatives` section or broken `Superseded by ADR-NNNN` reference
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

ADR_NUM_RE = re.compile(r"^(\d{4})-[a-z0-9-]+\.md$")
SUPERSEDED_REF_RE = re.compile(r"superseded\s+by\s+(?:ADR[- ]?)?(\d{4})", re.I)
STATUS_LINE_RE = re.compile(r"(?:^|\n)\s*\*{0,2}Status\*{0,2}:\*{0,2}\s*(.+)", re.I)


@dataclass
class AdrFinding:
    severity: str
    rule: str
    location: str
    message: str


def audit_adrs(target: Path) -> list[AdrFinding]:
    """Audit ADR files for numbering collisions, required sections, and supersede links."""
    findings: list[AdrFinding] = []
    if target.is_file():
        adr_files = [target]
    else:
        adr_files = sorted(
            p for p in target.glob("*.md") if p.name.lower() not in {"readme.md", "index.md"} and not p.is_symlink()
        )

    if not adr_files:
        return [AdrFinding("P1", "no-adr-files-found", str(target), "No ADR Markdown files found to audit.")]

    num_map: dict[str, list[str]] = defaultdict(list)
    for p in adr_files:
        m = ADR_NUM_RE.match(p.name)
        if m:
            num_map[m.group(1)].append(p.name)

    for num, names in sorted(num_map.items()):
        if len(names) > 1:
            findings.append(
                AdrFinding(
                    "P1",
                    "duplicate-adr-number",
                    ", ".join(names),
                    f"Multiple ADRs share prefix `{num}`; renumber sequentially.",
                )
            )

    known_nums = set(num_map)
    for p in adr_files:
        text = p.read_text(encoding="utf-8", errors="replace")
        lower = text.lower()
        name = p.name

        sm = STATUS_LINE_RE.search(text)
        if not sm:
            findings.append(AdrFinding("P0", "adr-missing-status", name, "ADR lacks explicit `Status:` metadata."))
        else:
            status_val = sm.group(1)
            sup = SUPERSEDED_REF_RE.search(status_val)
            if sup and known_nums and sup.group(1) not in known_nums:
                findings.append(
                    AdrFinding(
                        "P1",
                        "broken-superseding-adr-ref",
                        name,
                        f"Status references missing ADR-{sup.group(1)}.",
                    )
                )

        for req_sec in ("context", "decision", "consequences"):
            if not re.search(rf"^#+\s+.*\b{req_sec}\b", lower, re.M):
                findings.append(
                    AdrFinding(
                        "P0",
                        f"adr-missing-{req_sec}",
                        name,
                        f"ADR missing `## {req_sec.capitalize()}` section.",
                    )
                )

        if not re.search(r"^#+\s+.*\balternatives\b", lower, re.M):
            findings.append(
                AdrFinding(
                    "P1",
                    "adr-missing-alternatives",
                    name,
                    "ADR should document considered & rejected alternatives.",
                )
            )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit numbered ADR Markdown files for completeness and links.")
    parser.add_argument("target", type=Path, help="ADR file or docs/adr directory.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    findings = audit_adrs(args.target)
    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"ADR Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
