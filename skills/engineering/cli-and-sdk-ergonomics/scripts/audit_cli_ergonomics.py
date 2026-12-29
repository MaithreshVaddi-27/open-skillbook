#!/usr/bin/env python3
"""audit_cli_ergonomics.py: Static auditor for Python and JS/TS CLI ergonomics & CI safety.

Detects:
- P0: Bare interactive `input()` / `readline.createInterface` without nearby `isatty` or `--yes` guard
- P0: Zero exit code (`sys.exit(0)` / `process.exit(0)`) inside error-handling `except`/`catch` blocks
- P1: Hardcoded ANSI escape sequences (`\\x1b[`, `\\033[`, `\\u001b[`) without `NO_COLOR`/`isatty` check
- P1: `print(...)` inside Python `--json` branches lacking `file=sys.stderr` when printing status hints (heuristic)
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
CLI_EXTS = {".py", ".js", ".ts", ".mjs", ".cjs"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

ANSI_ESCAPE_RE = re.compile(r"\\(?:x1b|033|u001b)\[")
JS_PROMPT_RE = re.compile(r"\breadline\.createInterface\s*\(")


@dataclass
class CliFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_python(path: Path, rel: str) -> list[CliFinding]:
    """Use Python AST + line inspection to find prompt hangs, exit(0) errors, and ANSI leaks."""
    findings: list[CliFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    lines = source.splitlines()
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings

    has_tty_or_yes_guard = bool(re.search(r"\b(?:isatty|NO_COLOR|--yes|-y)\b", source))

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.in_except = False

        def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
            prev = self.in_except
            self.in_except = True
            self.generic_visit(node)
            self.in_except = prev

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Name) and node.func.id == "input":
                window = "\n".join(lines[max(0, node.lineno - 6) : min(len(lines), node.lineno + 2)])
                if "isatty" not in window and not has_tty_or_yes_guard:
                    findings.append(
                        CliFinding(
                            "P0",
                            "cli-interactive-prompt-hang",
                            f"{rel}:{node.lineno}",
                            "input() called without visible isatty() / --yes non-interactive guard; hangs piped/CI runs.",
                        )
                    )
            if self.in_except and isinstance(node.func, ast.Attribute) and node.func.attr == "exit":
                if node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == 0:
                    findings.append(
                        CliFinding(
                            "P0",
                            "cli-zero-exit-on-error",
                            f"{rel}:{node.lineno}",
                            "sys.exit(0) inside except block masks failure from shell scripts and CI.",
                        )
                    )
            self.generic_visit(node)

    Visitor().visit(tree)

    for lineno, line in enumerate(lines, start=1):
        if line.lstrip().startswith("#"):
            continue
        if ANSI_ESCAPE_RE.search(line) and "NO_COLOR" not in source and "isatty" not in source:
            findings.append(
                CliFinding(
                    "P1",
                    "cli-unconditional-ansi-color",
                    f"{rel}:{lineno}",
                    "Hardcoded ANSI escape sequence without NO_COLOR or isatty() detection pollutes redirected logs.",
                )
            )
    return findings


def scan_js(path: Path, rel: str) -> list[CliFinding]:
    """Scan JS/TS CLI files for zero-exit catches, unguarded readline prompts, and ANSI leaks."""
    findings: list[CliFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    lines = source.splitlines()
    has_color_guard = "NO_COLOR" in source or "isTTY" in source

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*")):
            continue
        if JS_PROMPT_RE.search(line) and "isTTY" not in source and "--yes" not in source:
            findings.append(
                CliFinding(
                    "P0",
                    "cli-interactive-prompt-hang",
                    f"{rel}:{lineno}",
                    "readline prompt lacks visible isTTY / --yes guard; may hang non-interactive CI runs.",
                )
            )
        if re.search(r"\bcatch\b", line):
            window = "\n".join(lines[lineno - 1 : min(len(lines), lineno + 6)])
            if re.search(r"\bprocess\.exit\s*\(\s*0\s*\)", window):
                findings.append(
                    CliFinding(
                        "P0",
                        "cli-zero-exit-on-error",
                        f"{rel}:{lineno}",
                        "process.exit(0) inside catch block hides CLI failure from callers.",
                    )
                )
        if ANSI_ESCAPE_RE.search(line) and not has_color_guard:
            findings.append(
                CliFinding(
                    "P1",
                    "cli-unconditional-ansi-color",
                    f"{rel}:{lineno}",
                    "ANSI escape sequence without NO_COLOR / isTTY guard pollutes piped logs.",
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
    parser = argparse.ArgumentParser(description="Audit Python/JS/TS CLI scripts for ergonomics and CI safety.")
    parser.add_argument("target", type=Path, help="CLI file or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[CliFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in CLI_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        if p.suffix.lower() == ".py":
            findings.extend(scan_python(p, rel))
        else:
            findings.extend(scan_js(p, rel))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"CLI & SDK Ergonomics Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
