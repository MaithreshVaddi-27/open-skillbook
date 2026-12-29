#!/usr/bin/env python3
"""check_data_hazards.py: Static data-correctness & cross-OS encoding hazard auditor.

Uses Python AST on .py files and targeted patterns on .js/.ts files to catch:
- P1: Python text open()/Path.read_text()/Path.write_text() missing explicit `encoding=`
- P1: Deprecated/naive `datetime.utcnow()` calls
- P1: JS/TS array `.sort()` with zero arguments (lexicographical trap on numbers)
- P1: JS/TS `new Date("YYYY-MM-DD")` UTC-midnight date-only shift trap
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
PY_EXTS = {".py"}
JS_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
MAX_BYTES = 1_500_000


@dataclass
class DataHazardFinding:
    severity: str
    rule: str
    location: str
    message: str


def _has_kw(node: ast.Call, name: str) -> bool:
    return any(kw.arg == name for kw in node.keywords)


def scan_python(path: Path, rel: str) -> list[DataHazardFinding]:
    """Audit Python source using AST for missing UTF-8 encoding and naive utcnow."""
    findings: list[DataHazardFinding] = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), filename=rel)
    except SyntaxError:
        return findings

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name) and node.func.id == "open":
            mode_arg = ""
            if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                mode_arg = node.args[1].value
            for kw in node.keywords:
                if kw.arg == "mode" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    mode_arg = kw.value.value
            if "b" not in mode_arg and not _has_kw(node, "encoding"):
                findings.append(
                    DataHazardFinding(
                        "P1",
                        "open-missing-encoding",
                        f"{rel}:{node.lineno}",
                        "`open()` in text mode without `encoding='utf-8'` fails on Windows non-UTF-8 locales.",
                    )
                )
        elif isinstance(node.func, ast.Attribute):
            if node.func.attr in {"read_text", "write_text"} and not _has_kw(node, "encoding"):
                findings.append(
                    DataHazardFinding(
                        "P1",
                        "path-missing-encoding",
                        f"{rel}:{node.lineno}",
                        f"`{node.func.attr}()` without `encoding='utf-8'` uses OS locale default.",
                    )
                )
            elif node.func.attr == "utcnow":
                findings.append(
                    DataHazardFinding(
                        "P1",
                        "naive-datetime-utcnow",
                        f"{rel}:{node.lineno}",
                        "`datetime.utcnow()` yields naive UTC datetime; use `datetime.now(timezone.utc)`.",
                    )
                )
    return findings


def scan_js(path: Path, rel: str) -> list[DataHazardFinding]:
    """Scan JS/TS files for bare .sort() and date-only new Date('YYYY-MM-DD')."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    findings: list[DataHazardFinding] = []
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "*", "/*")):
            continue
        if re.search(r"\.sort\s*\(\s*\)", line):
            findings.append(
                DataHazardFinding(
                    "P1",
                    "bare-js-sort",
                    f"{rel}:{lineno}",
                    "Bare `.sort()` sorts by UTF-16 strings ([10, 2]); pass an explicit comparator `(a, b) => a - b` or `localeCompare`.",
                )
            )
        if re.search(r"\bnew\s+Date\s*\(\s*['\"]\d{4}-\d{2}-\d{2}['\"]\s*\)", line):
            findings.append(
                DataHazardFinding(
                    "P1",
                    "js-date-only-utc-shift",
                    f"{rel}:{lineno}",
                    "`new Date('YYYY-MM-DD')` parses as UTC midnight and shifts backward in negative-offset timezones.",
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
    parser = argparse.ArgumentParser(description="Audit Python/JS/TS code for encoding, timezone, and sort traps.")
    parser.add_argument("target", type=Path, help="File or source directory to audit.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[DataHazardFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink() or p.stat().st_size > MAX_BYTES:
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        ext = p.suffix.lower()
        if ext in PY_EXTS:
            findings.extend(scan_python(p, rel))
        elif ext in JS_EXTS:
            findings.extend(scan_js(p, rel))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Data Correctness Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
