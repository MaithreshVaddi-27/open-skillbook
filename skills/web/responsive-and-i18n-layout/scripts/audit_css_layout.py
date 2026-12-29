#!/usr/bin/env python3
"""audit_css_layout.py: Zero-dependency static CSS/SCSS/module layout & i18n auditor.

Flags common horizontal-overflow, mobile-viewport, rigid-height, and physical-direction
patterns across CSS/SCSS files with file:line precision.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {"node_modules", ".git", ".next", "dist", "build", "out", ".venv", "venv"}
CSS_EXTENSIONS = {".css", ".scss", ".sass", ".less"}
MAX_BYTES = 1_000_000

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P1",
        "overflow-100vw",
        re.compile(r"\b(?:width|min-width)\s*:\s*100vw\b", re.I),
        "Replace `100vw` with `100%` to avoid horizontal scrollbar overflow.",
    ),
    (
        "P2",
        "mobile-100vh",
        re.compile(r"\b(?:height|min-height)\s*:\s*100vh\b", re.I),
        "Prefer `100dvh` (overlays) or `100svh` (heroes) with `100vh` fallback only if needed.",
    ),
    (
        "P1",
        "flex-nowrap",
        re.compile(r"\bflex-wrap\s*:\s*nowrap\b", re.I),
        "Use `flex-wrap: wrap` on growing rows, or isolate scrolling with `overflow-x: auto; max-width: 100%;`.",
    ),
    (
        "P2",
        "physical-direction",
        re.compile(
            r"(?:^|[;\s{])(?:margin-left|margin-right|padding-left|padding-right|border-left|border-right)\s*:",
            re.I,
        ),
        "Use CSS logical properties (`margin-inline-*`, `padding-inline-*`, `border-inline-*`) for RTL support.",
    ),
    (
        "P2",
        "physical-text-align",
        re.compile(r"\btext-align\s*:\s*(?:left|right)\b", re.I),
        "Prefer `text-align: start` or `text-align: end` for automatic LTR/RTL alignment.",
    ),
]


@dataclass
class CssFinding:
    severity: str
    rule: str
    location: str
    message: str


def strip_css_comments(text: str) -> str:
    """Replace CSS /* ... */ comments with spaces while preserving line numbers."""
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.DOTALL)


def scan_css_file(path: Path, root: Path) -> list[CssFinding]:
    """Scan one CSS/SCSS file line by line."""
    findings: list[CssFinding] = []
    if path.stat().st_size > MAX_BYTES:
        return findings
    cleaned = strip_css_comments(path.read_text(encoding="utf-8", errors="replace"))
    rel = path.relative_to(root).as_posix()
    for lineno, line in enumerate(cleaned.splitlines(), start=1):
        for sev, rule_id, pattern, msg in RULES:
            if pattern.search(line):
                findings.append(CssFinding(sev, rule_id, f"{rel}:{lineno}", msg))
    return findings


def _walk_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (cur_path / d).is_symlink())
        for name in sorted(names):
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out


def audit_target(target: Path) -> list[CssFinding]:
    """Audit a single CSS file or directory tree."""
    findings: list[CssFinding] = []
    if target.is_file():
        return scan_css_file(target, target.parent)
    for p in _walk_files(target):
        if p.suffix.lower() in CSS_EXTENSIONS:
            findings.extend(scan_css_file(p, target))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static CSS layout and RTL logical-property auditor.")
    parser.add_argument("target", type=Path, help="CSS file or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    findings = audit_target(args.target)
    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"CSS Layout & i18n Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] {f.rule} at {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
