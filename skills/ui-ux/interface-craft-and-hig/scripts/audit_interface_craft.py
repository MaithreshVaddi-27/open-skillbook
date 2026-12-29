#!/usr/bin/env python3
"""audit_interface_craft.py: Zero-dependency static auditor for UI craft, tactile motion, and HIG safety.

Scans .css, .scss, .html, .jsx, .tsx, .vue, .svelte, and .swift files to detect:
- P1: Full-height `100vh` / `h-screen` viewport traps that clip on mobile browser toolbars
- P1: Layout-thrashing CSS transitions animating `width`, `height`, `top`, `left`, `margin`, or `padding`
- P1: `@keyframes` animations in files omitting `@media (prefers-reduced-motion` fallbacks
- P1: `backdrop-filter: blur(...)` in CSS omitting `prefers-reduced-transparency` fallback
- P1: SwiftUI interactive controls with hardcoded small `.frame(...)` (< 44pt) missing `.contentShape`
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
CSS_EXTS = {".css", ".scss"}
UI_EXTS = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"}
SWIFT_EXTS = {".swift"}
ALL_EXTS = CSS_EXTS | UI_EXTS | SWIFT_EXTS
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

VH_100_RE = re.compile(r"\b100vh\b|\bh-screen\b|\bmin-h-screen\b")
LAYOUT_TRANSITION_RE = re.compile(
    r"transition(?:-property)?\s*:\s*[^;\n]*\b(?:all|width|height|top|left|right|bottom|margin|padding)\b",
    re.I,
)
KEYFRAME_RE = re.compile(r"@keyframes\s+[A-Za-z0-9_-]+")
BACKDROP_BLUR_RE = re.compile(r"backdrop-filter\s*:\s*[^;\n]*\bblur\(", re.I)
SWIFT_SMALL_FRAME_RE = re.compile(r"\.frame\s*\([^)]*(?:width|height)\s*:\s*(\d+)")


@dataclass
class CraftFinding:
    severity: str
    rule: str
    location: str
    message: str


def _strip_comments(source: str) -> str:
    source = re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m.group(0).count("\n"), source)
    return re.sub(r"(?m)(^|[^:\\])//.*$", r"\1", source)


def scan_file(path: Path, rel: str) -> list[CraftFinding]:
    findings: list[CraftFinding] = []
    ext = path.suffix.lower()
    raw = _strip_comments(path.read_text(encoding="utf-8", errors="replace"))
    lines = raw.splitlines()

    if ext in CSS_EXTS or ext in UI_EXTS:
        for idx, line in enumerate(lines, 1):
            loc = f"{rel}:{idx}"
            if VH_100_RE.search(line):
                findings.append(
                    CraftFinding(
                        "P1",
                        "viewport-100vh-trap",
                        loc,
                        "Use `100svh` / `min-h-[100svh]` (or intentional `100dvh`) instead of `100vh`/`h-screen` to avoid mobile Safari toolbar clipping.",
                    )
                )
            if ext in CSS_EXTS and LAYOUT_TRANSITION_RE.search(line):
                findings.append(
                    CraftFinding(
                        "P1",
                        "layout-thrashing-transition",
                        loc,
                        "Transition animates layout geometry (`all`/`width`/`height`/`top`/`left`/`margin`/`padding`); animate `transform` or `opacity` cleanly.",
                    )
                )

    if ext in CSS_EXTS:
        if KEYFRAME_RE.search(raw) and "prefers-reduced-motion" not in raw:
            m = KEYFRAME_RE.search(raw)
            lineno = raw[: m.start()].count("\n") + 1 if m else 1
            findings.append(
                CraftFinding(
                    "P1",
                    "keyframe-missing-reduced-motion",
                    f"{rel}:{lineno}",
                    "@keyframes animation lacks `@media (prefers-reduced-motion: reduce)` handling in stylesheet.",
                )
            )
        if BACKDROP_BLUR_RE.search(raw) and "prefers-reduced-transparency" not in raw:
            m = BACKDROP_BLUR_RE.search(raw)
            lineno = raw[: m.start()].count("\n") + 1 if m else 1
            findings.append(
                CraftFinding(
                    "P1",
                    "backdrop-without-transparency-guard",
                    f"{rel}:{lineno}",
                    "Translucent `backdrop-filter: blur(...)` lacks `@media (prefers-reduced-transparency: reduce)` solid fallback.",
                )
            )

    if ext in SWIFT_EXTS:
        for idx, line in enumerate(lines, 1):
            window = "\n".join(lines[max(0, idx - 6) : min(len(lines), idx + 4)])
            is_interactive = "Button" in window or "onTapGesture" in window
            if is_interactive:
                m = SWIFT_SMALL_FRAME_RE.search(line)
                if m and int(m.group(1)) < 44 and "contentShape" not in window:
                    findings.append(
                        CraftFinding(
                            "P1",
                            "swiftui-undersized-tap-target",
                            f"{rel}:{idx}",
                            f"Interactive SwiftUI control `.frame` dimension `{m.group(1)}pt` is below HIG 44pt target without `.contentShape(...)` expansion.",
                        )
                    )

    return findings


def scan_target(target: Path) -> list[CraftFinding]:
    files = [target] if target.is_file() else _walk_files(target, SKIP_DIRS)
    findings: list[CraftFinding] = []
    for p in files:
        if p.is_dir() or p.is_symlink() or any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        if p.suffix.lower() not in ALL_EXTS:
            continue
        if not target.is_file() and "assets" in p.parts:
            continue
        rel = p.as_posix() if target.is_file() else p.relative_to(target).as_posix()
        findings.extend(scan_file(p, rel))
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

def main() -> int:
    ap = argparse.ArgumentParser(description="Audit CSS, JSX, HTML, and SwiftUI interfaces for craft and HIG invariants.")
    ap.add_argument("target", nargs="?", default=".", help="File or directory to audit")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args()

    target = Path(args.target)
    if not target.exists():
        print(f"Target not found: {target}", file=sys.stderr)
        return 2

    findings = scan_target(target)
    blocking = [f for f in findings if f.severity in {"P0", "P1"}]
    if args.json:
        print(
            json.dumps(
                {
                    "target": str(target),
                    "count": len(findings),
                    "finding_count": len(findings),
                    "blocking_count": len(blocking),
                    "findings": [asdict(f) for f in findings],
                },
                indent=2,
            )
        )
    else:
        for f in findings:
            print(f"{f.severity} [{f.rule}] {f.location}: {f.message}")
        print(f"Interface Craft & HIG Audit: {len(findings)} finding(s)")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
