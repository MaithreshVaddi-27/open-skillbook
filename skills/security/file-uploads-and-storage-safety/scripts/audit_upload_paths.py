#!/usr/bin/env python3
"""audit_upload_paths.py: Static auditor for unsafe file upload, archive extraction,
and untrusted blob delivery patterns in Python and JS/TS codebases.

Uses Python AST on .py files (avoiding string/comment false positives) and focused
regex scanning on JS/TS files to catch:
- P0: Unfiltered zipfile.extractall() / tarfile.extractall() (Zip Slip / symlink hazards)
- P0: Path joining directly with upload filename attributes without basename/containment
- P1: Uncapped image decompression (Image.MAX_IMAGE_PIXELS = None) or inline SVG/user blob delivery hints
- P1: Presigned URL creation missing length bounds or ContentType conditions (heuristic)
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

UPLOAD_NAME_ATTRS = {"filename", "originalname", "originalFilename", "client_filename"}
JS_UPLOAD_JOIN_RE = re.compile(
    r"\bpath\.(?:join|resolve)\s*\(.*?(?:originalname|filename|originalFilename)\b"
)
JS_UNSAFE_EXTRACT_RE = re.compile(r"\b(?:unzipper\.Extract|AdmZip\([^)]*\)\.extractAllTo)\b")
INLINE_SVG_RE = re.compile(r"['\"]image/svg\+xml['\"]")


@dataclass
class UploadFinding:
    severity: str
    rule: str
    location: str
    message: str


def _contains_upload_name(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Attribute) and child.attr in UPLOAD_NAME_ATTRS:
            return True
    return False


def scan_python(path: Path, rel: str) -> list[UploadFinding]:
    """Use Python AST to detect archive extraction and upload filename path hazards."""
    findings: list[UploadFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings

    class Visitor(ast.NodeVisitor):
        def visit_Assign(self, node: ast.Assign) -> None:
            for target in node.targets:
                if (
                    isinstance(target, ast.Attribute)
                    and target.attr == "MAX_IMAGE_PIXELS"
                    and isinstance(node.value, ast.Constant)
                    and node.value.value is None
                ):
                    findings.append(
                        UploadFinding(
                            "P1",
                            "disabled-pixel-limit",
                            f"{rel}:{node.lineno}",
                            "Image.MAX_IMAGE_PIXELS = None disables decompression bomb protection; set an explicit cap.",
                        )
                    )
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Attribute) and node.func.attr == "extractall":
                filter_kw = next((kw for kw in node.keywords if kw.arg == "filter"), None)
                is_data_filter = (
                    filter_kw is not None
                    and isinstance(filter_kw.value, ast.Constant)
                    and filter_kw.value.value == "data"
                )
                if not is_data_filter:
                    findings.append(
                        UploadFinding(
                            "P0",
                            "unsafe-archive-extractall",
                            f"{rel}:{node.lineno}",
                            "Unfiltered extractall() risks Zip Slip traversal, symlinks, and zip bombs; validate members/paths/bytes manually.",
                        )
                    )

            if isinstance(node.func, ast.Attribute) and node.func.attr == "join":
                if _contains_upload_name(node):
                    findings.append(
                        UploadFinding(
                            "P0",
                            "raw-upload-filename-path",
                            f"{rel}:{node.lineno}",
                            "Joining filesystem path with raw upload filename enables path traversal; use server-generated UUID keys.",
                        )
                    )

            if isinstance(node.func, ast.Name) and node.func.id == "open":
                if node.args and _contains_upload_name(node.args[0]):
                    findings.append(
                        UploadFinding(
                            "P0",
                            "raw-upload-filename-open",
                            f"{rel}:{node.lineno}",
                            "Opening path built from raw upload filename enables arbitrary file overwrite/read.",
                        )
                    )

            if isinstance(node.func, ast.Attribute) and node.func.attr == "generate_presigned_url":
                window = ast.get_source_segment(source, node) or ""
                if "put_object" in window and "ContentLength" not in window and "content-length" not in window.lower():
                    findings.append(
                        UploadFinding(
                            "P1",
                            "presigned-put-missing-size-bound",
                            f"{rel}:{node.lineno}",
                            "Presigned upload missing visible content-length condition; prefer presigned POST with content-length-range.",
                        )
                    )
            self.generic_visit(node)

    Visitor().visit(tree)
    return findings


def scan_js(path: Path, rel: str) -> list[UploadFinding]:
    """Scan JS/TS files for raw upload filename joins, unsafe extraction, and inline SVG serving."""
    findings: list[UploadFinding] = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*")):
            continue
        if JS_UPLOAD_JOIN_RE.search(line):
            findings.append(
                UploadFinding(
                    "P0",
                    "raw-upload-filename-path",
                    f"{rel}:{lineno}",
                    "path.join/resolve uses raw upload filename; generate a server-owned UUID key instead.",
                )
            )
        if JS_UNSAFE_EXTRACT_RE.search(line):
            findings.append(
                UploadFinding(
                    "P0",
                    "unsafe-archive-extractall",
                    f"{rel}:{lineno}",
                    "Bulk archive extraction without member path/symlink/size validation risks Zip Slip and zip bombs.",
                )
            )
        if INLINE_SVG_RE.search(line) and "attachment" not in line and "nosniff" not in line:
            findings.append(
                UploadFinding(
                    "P1",
                    "inline-svg-content-type",
                    f"{rel}:{lineno}",
                    "Serving SVG without attachment/sanitization/sandbox origin risks stored XSS.",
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
    parser = argparse.ArgumentParser(description="Audit file upload, archive extraction, and blob delivery code.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[UploadFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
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
        print(f"Upload & Storage Safety Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
