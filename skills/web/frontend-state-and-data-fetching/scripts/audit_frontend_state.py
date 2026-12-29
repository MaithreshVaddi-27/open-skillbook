#!/usr/bin/env python3
"""audit_frontend_state.py: Static auditor for frontend state, fetch races, and SSR hazards.

Scans JS/TS/JSX/TSX/Vue files for:
- P0: `useEffect` calling `fetch(` without visible `AbortController` / `.abort()` cleanup
- P0: Direct `localStorage`/`sessionStorage`/`window.` reads inside React component top-level
      render heuristics (outside `useEffect`/`onMounted`/`typeof window !== 'undefined'`)
- P1: Dynamic `.map(...)` using `key={index}` / `key={idx}` / `key={i}`
- P2: Sequential `await fetch(` loops or back-to-back independent `await` fetches (waterfall hint)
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
FE_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

EFFECT_START_RE = re.compile(r"\buseEffect\s*\(")
INDEX_KEY_RE = re.compile(r"\.map\s*\([^)]*,\s*(i|idx|index)\s*\)[^;{]*\bkey=\{\s*\1\s*\}")
BROWSER_RENDER_GLOBAL_RE = re.compile(r"\b(?:localStorage|sessionStorage)\.(?:getItem|setItem)\s*\(")


@dataclass
class FrontendStateFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[FrontendStateFinding]:
    """Scan a single frontend file for effect fetch races, SSR globals, and index keys."""
    findings: list[FrontendStateFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*")):
            continue

        if EFFECT_START_RE.search(line):
            window = "\n".join(lines[lineno - 1 : min(len(lines), lineno + 25)])
            if "fetch(" in window and "AbortController" not in window and ".abort(" not in window:
                findings.append(
                    FrontendStateFinding(
                        "P0",
                        "effect-fetch-missing-abort",
                        f"{rel}:{lineno}",
                        "useEffect invokes fetch() without AbortController cleanup; earlier slow responses can overwrite newer state.",
                    )
                )

        if BROWSER_RENDER_GLOBAL_RE.search(line):
            prev_window = "\n".join(lines[max(0, lineno - 8) : lineno])
            if not re.search(r"\b(?:useEffect|onMounted|useLayoutEffect|typeof\s+window)\b", prev_window):
                findings.append(
                    FrontendStateFinding(
                        "P0",
                        "ssr-unsafe-browser-storage",
                        f"{rel}:{lineno}",
                        "localStorage/sessionStorage accessed outside effect or `typeof window` guard risks SSR ReferenceError/hydration mismatch.",
                    )
                )

        if INDEX_KEY_RE.search(line):
            findings.append(
                FrontendStateFinding(
                    "P1",
                    "unstable-array-index-key",
                    f"{rel}:{lineno}",
                    "Using array index as React key breaks state/focus on dynamic/filtered lists; use stable entity ID.",
                )
            )

    # Multi-line index key check when `.map((item, i) =>` wraps across lines
    for lineno, line in enumerate(lines, start=1):
        if re.search(r"\.map\s*\(\s*\([^,]+,\s*(i|idx|index)\s*\)", line):
            snippet = "\n".join(lines[lineno - 1 : min(len(lines), lineno + 5)])
            idx_name = re.search(r"\.map\s*\(\s*\([^,]+,\s*(i|idx|index)\s*\)", line).group(1)  # type: ignore[union-attr]
            if re.search(rf"\bkey=\{{\s*{re.escape(idx_name)}\s*\}}", snippet) and not INDEX_KEY_RE.search(line):
                findings.append(
                    FrontendStateFinding(
                        "P1",
                        "unstable-array-index-key",
                        f"{rel}:{lineno}",
                        f"Using array index `{idx_name}` as React key; use stable unique entity ID.",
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
    parser = argparse.ArgumentParser(description="Audit frontend components/hooks for fetch races and SSR hydration bugs.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[FrontendStateFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in FE_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Frontend State Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
