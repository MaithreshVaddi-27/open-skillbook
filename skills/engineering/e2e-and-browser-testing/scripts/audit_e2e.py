#!/usr/bin/env python3
"""audit_e2e.py: Static linter for Playwright, Cypress, and Selenium E2E anti-patterns.

Detects high-confidence flake and false-green patterns in JS/TS/Python E2E specs:
- P0: Focus markers (.only) committed in suite or fixed arbitrary sleeps (waitForTimeout, cy.wait(<ms>), time.sleep)
- P1: waitForLoadState('networkidle'), non-retrying snapshot assertions (expect(await *.isVisible())),
      brittle index/XPath selectors (.nth(, xpath=), or try/catch blocks swallowing assertions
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
E2E_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P0",
        "committed-test-only",
        re.compile(r"\b(?:test|it|describe|context|specify)\.only\s*\("),
        "Committed `.only()` skips the rest of the test suite in CI; remove before merging.",
    ),
    (
        "P0",
        "arbitrary-sleep-wait",
        re.compile(r"\b(?:waitForTimeout|time\.sleep|asyncio\.sleep)\s*\(|\bcy\.wait\s*\(\s*\d+\s*\)"),
        "Arbitrary fixed sleep causes CI flakes and slows suites; use auto-retrying web-first assertions.",
    ),
    (
        "P1",
        "networkidle-wait-trap",
        re.compile(r"waitForLoadState\s*\(\s*['\"]networkidle['\"]"),
        "waitForLoadState('networkidle') hangs on polling/SSE/analytics; wait on visible UI state or specific response.",
    ),
    (
        "P1",
        "non-retrying-visibility-check",
        re.compile(r"expect\s*\(\s*await\s+.+?\.(?:isVisible|isEnabled|isChecked|textContent)\s*\(\s*\)\s*\)"),
        "Snapshot boolean/text reads bypass Playwright auto-retry; use `await expect(locator).toBeVisible()`.",
    ),
    (
        "P1",
        "brittle-index-or-xpath-selector",
        re.compile(r"\.nth\s*\(\s*\d+\s*\)|['\"]xpath=|//\w+\[\d+\]"),
        "Index `.nth()` or positional XPath breaks on layout edits; prefer getByRole/getByLabel/getByTestId.",
    ),
    (
        "P2",
        "skipped-test-marker",
        re.compile(r"\b(?:test|it|describe)\.skip\s*\(|@pytest\.mark\.skip\b"),
        "Verify skipped E2E test has an active tracking issue and is not masking a regression.",
    ),
]


@dataclass
class E2EFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[E2EFinding]:
    """Scan a single E2E spec or helper file for common flake/brittleness hazards."""
    findings: list[E2EFinding] = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "#", "/*", "*")):
            continue
        for sev, rule_id, pat, msg in RULES:
            if pat.search(line):
                findings.append(E2EFinding(sev, rule_id, f"{rel}:{lineno}", msg))
        if re.match(r"^\s*catch\s*(?:\([^)]*\))?\s*\{\s*\}\s*$", line) or re.match(r"^\s*except\b.*:\s*pass\s*$", line):
            findings.append(
                E2EFinding(
                    "P1",
                    "swallowed-e2e-error",
                    f"{rel}:{lineno}",
                    "Empty catch/except inside E2E test can silently hide failed locators or assertions.",
                )
            )
    return findings



def _walk_files(root: Path, skip_dirs: set[str]) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not (cur_path / d).is_symlink())
        for name in sorted(names):
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit browser E2E specs for flake and anti-patterns.")
    parser.add_argument("target", type=Path, help="Spec file or E2E directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[E2EFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in E2E_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"E2E Reliability Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
