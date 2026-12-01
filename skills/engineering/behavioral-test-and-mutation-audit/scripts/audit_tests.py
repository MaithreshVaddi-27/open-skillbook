#!/usr/bin/env python3
"""audit_tests.py: Zero-dependency static test-suite hygiene auditor.

Detects:
- P0: tautological `assert True` / `expect(true).toBe(true)` and swallowed errors (`except ...: pass`, `catch (...) {}`)
- P1: skipped/disabled tests (`@pytest.mark.skip`, `@unittest.skip`, `.skip(`, `t.Skip(`) and hardcoded `sleep(` in tests
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
TEST_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".go", ".rs", ".java", ".rb"}
MAX_BYTES = 1_500_000

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P0",
        "tautological-assertion",
        re.compile(r"^\s*assert\s+True\b|expect\(\s*true\s*\)\.toBe\(\s*true\s*\)", re.I),
        "Assertion always succeeds regardless of product behavior; assert real output or invariant.",
    ),
    (
        "P0",
        "swallowed-error-in-test",
        re.compile(r"^\s*except(?:\s+[\w.]+)?\s*:\s*pass\s*$|^\s*catch\s*\([^)]*\)\s*\{\s*\}\s*$"),
        "Test swallows exception silently; use explicit assertRaises/rejects or let errors fail.",
    ),
    (
        "P1",
        "skipped-test",
        re.compile(r"@(?:pytest\.mark|unittest)\.skip\b|\b(?:it|test|describe)\.skip\s*\(|\bxit\s*\(|\bt\.Skip(?:f)?\s*\("),
        "Skipped/disabled test hides regressions; fix, remove, or document explicit environment guard.",
    ),
    (
        "P1",
        "sleep-in-test",
        re.compile(r"\b(?:time\.sleep|asyncio\.sleep|Thread\.sleep)\s*\(|\bnew\s+Promise\([^)]*setTimeout\b"),
        "Hardcoded sleep causes timing flakes and slow CI; synchronize on events, futures, or injected clock.",
    ),
]


@dataclass
class TestAuditFinding:
    severity: str
    rule: str
    location: str
    message: str


def is_test_file(path: Path) -> bool:
    name = path.name.lower()
    return (
        path.suffix.lower() in TEST_EXTS
        and (
            name.startswith("test_")
            or name.endswith(("_test.py", "_test.go", ".test.js", ".test.ts", ".test.tsx", ".spec.js", ".spec.ts", ".spec.tsx"))
            or "tests" in {part.lower() for part in path.parts}
            or "__tests__" in {part.lower() for part in path.parts}
        )
    )


def scan_file(path: Path, root: Path) -> list[TestAuditFinding]:
    """Scan a single test file for tautologies, skips, swallows, and sleeps."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[TestAuditFinding] = []
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "*")):
            continue
        for sev, rule_id, pat, msg in RULES:
            if pat.search(line):
                findings.append(TestAuditFinding(sev, rule_id, f"{rel}:{lineno}", msg))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static test-suite hygiene and flake auditor.")
    parser.add_argument("target", type=Path, help="Test file or tests directory.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else sorted(args.target.rglob("*"))
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[TestAuditFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.stat().st_size > MAX_BYTES:
            continue
        if args.target.is_file() or is_test_file(p):
            findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Test Hygiene Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
