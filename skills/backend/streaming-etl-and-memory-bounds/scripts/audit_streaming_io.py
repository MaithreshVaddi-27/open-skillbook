#!/usr/bin/env python3
"""audit_streaming_io.py: Zero-dependency static auditor for unbounded RAM I/O & ETL pipelines.

Uses Python AST on .py files and targeted checks on JS/TS files to detect:
- P0: `list(csv.reader(...))` / `list(csv.DictReader(...))` materializing entire CSVs in RAM
- P0: `requests.get`/`post` inside import/export/stream/feed functions missing `stream=True`
- P1: Unbounded `.read()`, `.readlines()`, or `.fetchall()` inside import/export/etl/batch/stream handlers
- P1: `fs.readFileSync` inside JS/TS import/export/stream/etl handlers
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
SELF_PATH = Path(__file__).resolve()

STREAM_FN_HINT_RE = re.compile(r"(?:import|export|etl|stream|ingest|batch|csv|ndjson|feed|download|upload|bulk)", re.I)


@dataclass
class StreamingFinding:
    severity: str
    rule: str
    location: str
    message: str


def _is_csv_reader_call(node: ast.AST) -> bool:
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return node.func.attr in {"reader", "DictReader"}
    return False


def scan_python(path: Path, rel: str) -> list[StreamingFinding]:
    """Use Python AST to catch full-file CSV materialization, unbounded read/fetchall, and non-streaming HTTP pulls."""
    findings: list[StreamingFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.fn_name = ""

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            prev = self.fn_name
            self.fn_name = node.name
            self.generic_visit(node)
            self.fn_name = prev

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            prev = self.fn_name
            self.fn_name = node.name
            self.generic_visit(node)
            self.fn_name = prev

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Name) and node.func.id == "list" and node.args:
                if _is_csv_reader_call(node.args[0]):
                    findings.append(
                        StreamingFinding(
                            "P0",
                            "full-csv-list-materialization",
                            f"{rel}:{node.lineno}",
                            "list(csv.reader/DictReader) buffers the entire CSV into RAM; iterate lazily in fixed batches.",
                        )
                    )

            in_stream_fn = bool(STREAM_FN_HINT_RE.search(self.fn_name) or STREAM_FN_HINT_RE.search(rel))

            if in_stream_fn and isinstance(node.func, ast.Attribute):
                if node.func.attr in {"read", "readlines"} and not node.args:
                    findings.append(
                        StreamingFinding(
                            "P1",
                            "unbounded-file-read-in-stream-handler",
                            f"{rel}:{node.lineno}",
                            f"Unbounded `.{node.func.attr}()` inside `{self.fn_name or rel}` risks OOM; iterate in chunks/lines.",
                        )
                    )
                if node.func.attr == "fetchall":
                    findings.append(
                        StreamingFinding(
                            "P1",
                            "unbounded-fetchall-in-stream-handler",
                            f"{rel}:{node.lineno}",
                            "`.fetchall()` inside stream/export handler loads entire result set into RAM; use keyset chunks or `fetchmany()`.",
                        )
                    )
                if (
                    isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "requests"
                    and node.func.attr in {"get", "post"}
                ):
                    has_stream_true = any(
                        kw.arg == "stream" and isinstance(kw.value, ast.Constant) and kw.value.value is True
                        for kw in node.keywords
                    )
                    if not has_stream_true:
                        findings.append(
                            StreamingFinding(
                                "P0",
                                "http-pull-missing-stream-true",
                                f"{rel}:{node.lineno}",
                                f"requests.{node.func.attr}() in `{self.fn_name or rel}` lacks `stream=True` and incremental byte cap.",
                            )
                        )
            self.generic_visit(node)

    Visitor().visit(tree)
    return findings


def scan_js(path: Path, rel: str) -> list[StreamingFinding]:
    """Scan JS/TS import/export/ETL modules for sync whole-file reads."""
    findings: list[StreamingFinding] = []
    if not STREAM_FN_HINT_RE.search(rel):
        return findings
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*")):
            continue
        if re.search(r"\b(?:fs\.)?readFileSync\s*\(", line):
            findings.append(
                StreamingFinding(
                    "P1",
                    "sync-full-file-read-in-etl",
                    f"{rel}:{lineno}",
                    "readFileSync() loads entire file synchronously into RAM; use `fs.createReadStream()` + `stream.pipeline()`.",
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
    parser = argparse.ArgumentParser(description="Audit ETL/import/export code for unbounded RAM materialization.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[StreamingFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.stat().st_size > MAX_BYTES:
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
        print(f"Streaming ETL & Memory Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
