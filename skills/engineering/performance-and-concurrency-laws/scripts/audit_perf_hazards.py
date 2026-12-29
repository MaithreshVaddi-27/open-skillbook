#!/usr/bin/env python3
"""audit_perf_hazards.py: Zero-dependency static concurrency & performance hazard auditor.

Uses Python AST on .py files (no comment/string false positives) and focused regex checks
on JS/TS files to detect:
- P0: Sync blocking calls (time.sleep, requests.*, subprocess.run) inside Python `async def`
- P1: Sync FS calls (readFileSync/writeFileSync) inside JS/TS `async` functions, and
  unbounded `Promise.all(*.map(...))` fan-out
- P2: re.compile() inside Python loops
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

SYNC_BLOCKERS = {
    ("time", "sleep"),
    ("requests", "get"),
    ("requests", "post"),
    ("requests", "put"),
    ("requests", "delete"),
    ("requests", "request"),
    ("subprocess", "run"),
    ("subprocess", "check_output"),
}


@dataclass
class PerfFinding:
    severity: str
    rule: str
    location: str
    message: str


def _call_pair(node: ast.Call) -> tuple[str, str] | None:
    if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
        return (node.func.value.id, node.func.attr)
    return None


def scan_python(path: Path, rel: str) -> list[PerfFinding]:
    """Use Python AST to find event-loop blockers inside async def and loop regex compiles."""
    findings: list[PerfFinding] = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), filename=rel)
    except SyntaxError:
        return findings

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.in_async = False
            self.loop_depth = 0

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            prev = self.in_async
            self.in_async = True
            self.generic_visit(node)
            self.in_async = prev

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            # Nested sync def executes synchronously when called, not directly via await; track cleanly.
            prev = self.in_async
            self.in_async = False
            self.generic_visit(node)
            self.in_async = prev

        def visit_For(self, node: ast.For) -> None:
            self.loop_depth += 1
            self.generic_visit(node)
            self.loop_depth -= 1

        def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
            self.loop_depth += 1
            self.generic_visit(node)
            self.loop_depth -= 1

        def visit_While(self, node: ast.While) -> None:
            self.loop_depth += 1
            self.generic_visit(node)
            self.loop_depth -= 1

        def visit_Call(self, node: ast.Call) -> None:
            pair = _call_pair(node)
            if pair:
                if self.in_async and pair in SYNC_BLOCKERS:
                    findings.append(
                        PerfFinding(
                            "P0",
                            "sync-call-in-async",
                            f"{rel}:{node.lineno}",
                            f"Synchronous `{pair[0]}.{pair[1]}()` inside `async def` blocks the event loop.",
                        )
                    )
                if self.loop_depth > 0 and pair == ("re", "compile"):
                    findings.append(
                        PerfFinding(
                            "P2",
                            "regex-compile-in-loop",
                            f"{rel}:{node.lineno}",
                            "`re.compile()` inside loop repeats compilation; hoist to module/function outer scope.",
                        )
                    )
            self.generic_visit(node)

    Visitor().visit(tree)
    return findings


def scan_js(path: Path, rel: str) -> list[PerfFinding]:
    """Scan JS/TS files for sync FS inside async functions and unbounded Promise.all(.map)."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    findings: list[PerfFinding] = []
    in_async = False

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "*", "/*")):
            continue
        if re.search(r"\basync\s+(?:function\b|\([^)]*\)\s*=>|[A-Za-z_]\w*\s*\()", line):
            in_async = True
        if in_async and re.search(r"\b(?:readFileSync|writeFileSync|execSync)\s*\(", line):
            findings.append(
                PerfFinding(
                    "P1",
                    "sync-call-in-async",
                    f"{rel}:{lineno}",
                    "Synchronous FS/exec call inside async function stalls the Node event loop.",
                )
            )
        if re.search(r"\bPromise\.all\s*\(\s*\w+\.map\s*\(", line):
            findings.append(
                PerfFinding(
                    "P1",
                    "unbounded-promise-all",
                    f"{rel}:{lineno}",
                    "Unbounded `Promise.all(items.map(...))` risks connection exhaustion/OOM; cap concurrency (p-limit/batches).",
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
    parser = argparse.ArgumentParser(description="Audit Python/JS/TS code for concurrency and performance hazards.")
    parser.add_argument("target", type=Path, help="File or source directory to audit.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[PerfFinding] = []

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
        print(f"Perf & Concurrency Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
