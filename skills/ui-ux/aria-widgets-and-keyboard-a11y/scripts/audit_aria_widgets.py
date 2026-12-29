#!/usr/bin/env python3
"""audit_aria_widgets.py: Static auditor for interactive ARIA widget and keyboard hazards.

Scans HTML, JSX, TSX, Vue, Svelte, and CSS files for:
- P0: `<div`/`<span` with `onClick`/`@click` missing `role` or `onKeyDown`/`onKeyUp`
- P0: Positive `tabIndex={1}` / `tabindex="2"` anti-pattern overriding DOM tab order
- P0: `aria-hidden="true"` on inherently focusable `<button`/`<a href`/`<input` or `tabIndex={0}`
- P1: `role="dialog"` / `role="alertdialog"` missing `aria-label` or `aria-labelledby`
- P1: CSS `outline: none` / `outline: 0` in stylesheets without `:focus-visible` nearby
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
UI_EXTS = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".css", ".scss"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

CLICKABLE_NON_SEMANTIC_RE = re.compile(r"<(?:div|span)\b[^>]*(?:onClick|@click|onclick)\s*=", re.I)
POSITIVE_TABINDEX_RE = re.compile(r"\btabindex\s*=\s*(?:\{\s*([1-9]\d*)\s*\}|['\"]([1-9]\d*)['\"])", re.I)
ARIA_HIDDEN_TRUE_RE = re.compile(r"aria-hidden\s*=\s*(?:\{\s*true\s*\}|['\"]true['\"])", re.I)
DIALOG_ROLE_RE = re.compile(r"role\s*=\s*['\"](?:alert)?dialog['\"]", re.I)
OUTLINE_NONE_RE = re.compile(r"outline\s*:\s*(?:none|0)\b", re.I)


@dataclass
class AriaFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[AriaFinding]:
    """Scan markup or CSS file for ARIA widget and keyboard accessibility defects."""
    findings: list[AriaFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    is_css = path.suffix.lower() in {".css", ".scss"}

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*", "<!--")):
            continue

        if is_css:
            if OUTLINE_NONE_RE.search(line):
                window = "\n".join(lines[max(0, lineno - 4) : min(len(lines), lineno + 6)])
                if ":focus-visible" not in window:
                    findings.append(
                        AriaFinding(
                            "P1",
                            "focus-outline-removed",
                            f"{rel}:{lineno}",
                            "outline: none/0 removes keyboard focus ring; style a clear :focus-visible ring instead.",
                        )
                    )
            continue

        if CLICKABLE_NON_SEMANTIC_RE.search(line):
            window = "\n".join(lines[lineno - 1 : min(len(lines), lineno + 3)])
            has_kbd = bool(re.search(r"\b(?:onKeyDown|onKeyUp|@keydown|onkeydown)\b", window, re.I))
            if not has_kbd:
                findings.append(
                    AriaFinding(
                        "P0",
                        "non-semantic-clickable-element",
                        f"{rel}:{lineno}",
                        "Clickable <div>/<span> lacks keyboard semantics; use native <button type='button'> or <a href>.",
                    )
                )

        if POSITIVE_TABINDEX_RE.search(line):
            findings.append(
                AriaFinding(
                    "P0",
                    "positive-tabindex-antipattern",
                    f"{rel}:{lineno}",
                    "Positive tabIndex breaks natural keyboard tab order; use DOM order with 0 or -1 only.",
                )
            )

        if ARIA_HIDDEN_TRUE_RE.search(line):
            if re.search(r"<(?:button|a\b[^>]*href|input|select|textarea)\b|tabindex\s*=\s*(?:\{\s*0\s*\}|['\"]0['\"])", line, re.I):
                findings.append(
                    AriaFinding(
                        "P0",
                        "aria-hidden-on-focusable",
                        f"{rel}:{lineno}",
                        "aria-hidden='true' placed on focusable control traps keyboard focus invisibly; use disabled or inert.",
                    )
                )

        if DIALOG_ROLE_RE.search(line):
            window = "\n".join(lines[max(0, lineno - 1) : min(len(lines), lineno + 4)])
            if "aria-label" not in window.lower() and "aria-labelledby" not in window.lower():
                findings.append(
                    AriaFinding(
                        "P1",
                        "dialog-missing-accessible-name",
                        f"{rel}:{lineno}",
                        "role='dialog' lacks aria-labelledby or aria-label accessible name.",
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
    parser = argparse.ArgumentParser(description="Audit HTML/JSX/Vue/CSS for ARIA widget and keyboard accessibility defects.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[AriaFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in UI_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"ARIA Widgets & Keyboard Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
