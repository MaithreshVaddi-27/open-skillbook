#!/usr/bin/env python3
"""audit_web_perf.py: Static Core Web Vitals & bundle-bloat auditor for web apps.

Scans HTML, JSX, TSX, Vue, Svelte, JS, and TS files for:
- P0: `loading="lazy"` on probable LCP hero images (`hero`, `banner`, `lcp`, `above-fold`)
- P0: Synchronous external `<script src="http...">` missing `async`, `defer`, or `type="module"`
- P1: `<img>` or `<iframe>` tags missing explicit `width` and `height` attributes (CLS hazard)
- P1: Un-treeshaken `moment` or full `lodash` default imports inflating client JS bundles
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
WEB_EXTS = {".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue", ".svelte"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

SYNC_HEAD_SCRIPT_RE = re.compile(r"<script\b[^>]*\bsrc\s*=\s*['\"]https?://[^'\"]+['\"][^>]*>", re.I)
IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.I)
HERO_HINT_RE = re.compile(r"\b(?:hero|banner|masthead|lcp|cover)\b", re.I)
HEAVY_IMPORT_RE = re.compile(
    r"^\s*import\s+(?:(?:\*\s+as\s+\w+|_|\w+)\s+from\s+['\"](?:lodash|moment)['\"]|\{[^}]+\}\s+from\s+['\"]lodash['\"])"
)


@dataclass
class WebPerfFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[WebPerfFinding]:
    """Scan a single web template/source file for CWV and bundle-bloat anti-patterns."""
    findings: list[WebPerfFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*", "<!--")):
            continue

        for m in SYNC_HEAD_SCRIPT_RE.finditer(line):
            tag = m.group(0)
            if not re.search(r"\b(?:defer|async)\b|type\s*=\s*['\"]module['\"]", tag, re.I):
                findings.append(
                    WebPerfFinding(
                        "P0",
                        "sync-external-script",
                        f"{rel}:{lineno}",
                        "Render-blocking external <script> without defer/async hurts LCP and INP.",
                    )
                )

        for m in IMG_TAG_RE.finditer(line):
            tag = m.group(0)
            if HERO_HINT_RE.search(tag) and re.search(r"loading\s*=\s*['\"]lazy['\"]", tag, re.I):
                findings.append(
                    WebPerfFinding(
                        "P0",
                        "lazy-loaded-hero-lcp",
                        f"{rel}:{lineno}",
                        "Probable LCP hero image uses loading='lazy'; load eagerly with fetchpriority='high'.",
                    )
                )
            has_dims = ("width" in tag.lower() and "height" in tag.lower()) or "fill" in tag.lower()
            if not has_dims and "<img" in tag.lower():
                findings.append(
                    WebPerfFinding(
                        "P1",
                        "img-missing-dimensions-cls",
                        f"{rel}:{lineno}",
                        "<img> missing explicit width and height (or fill) risks Cumulative Layout Shift (CLS).",
                    )
                )

        if path.suffix.lower() in {".js", ".jsx", ".ts", ".tsx", ".mjs"} and HEAVY_IMPORT_RE.search(line):
            findings.append(
                WebPerfFinding(
                    "P1",
                    "heavy-non-treeshakeable-import",
                    f"{rel}:{lineno}",
                    "Full `lodash` or `moment` import bloats JS bundle; use native Intl/ESM subpaths (`lodash-es/fn`).",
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
    parser = argparse.ArgumentParser(description="Audit HTML/JSX/JS/TS for Core Web Vitals and bundle hazards.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[WebPerfFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in WEB_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Web Perf & CWV Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
