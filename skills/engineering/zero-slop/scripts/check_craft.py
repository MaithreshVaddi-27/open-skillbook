#!/usr/bin/env python3
"""check_craft.py: Zero-dependency static detector for synthetic AI filler in prose and code.

Scans Markdown outside fenced code blocks for stock AI-writing tells, and scans
source code for swallowed exceptions, unfinished stubs, debug dumps, and narrator comments.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", "out", ".venv", "venv", "__pycache__"}
PROSE_EXTS = {".md", ".mdx", ".txt"}
CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".rb", ".php"}
MAX_BYTES = 1_000_000
SELF_PATH = Path(__file__).resolve()

PROSE_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P2",
        "staged-opener",
        re.compile(r"\b(?:in today's (?:fast-paced|rapidly evolving)|let's dive (?:deep )?into|at the end of the day)\b", re.I),
        "Delete throat-clearing opener; lead directly with the subject or fact.",
    ),
    (
        "P2",
        "ai-hype-vocab",
        re.compile(r"\b(?:delve into|testament to|game-?changer|revolutionize|paradigm shift|seamlessly|holistic solution|unlock the full potential|embark on a journey|foster a seamless)\b", re.I),
        "Replace empty hype phrasing with plain, concrete language.",
    ),
    (
        "P2",
        "performative-closer",
        re.compile(r"\b(?:ultimately,\s+this serves as|in conclusion,\s+it is clear|as an AI language model)\b", re.I),
        "Delete performative summary closer; end on the last concrete fact or next step.",
    ),
    (
        "P3",
        "not-just-contrast",
        re.compile(r"\b(?:doesn't|does not|isn't|is not) just\b.{1,60}\b(?:it's|it is|—)\b", re.I),
        "State what the thing does directly instead of staged contrast.",
    ),
]

CODE_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P0",
        "swallowed-exception",
        re.compile(r"^\s*except(?:\s+[\w.]+)?\s*:\s*pass\s*$|^\s*catch\s*\([^)]*\)\s*\{\s*\}\s*$"),
        "Do not silently swallow errors; handle, propagate, or log with context.",
    ),
    (
        "P1",
        "unfinished-stub",
        re.compile(r"\b(?:TODO|FIXME)\b|NotImplementedError|throw new Error\(['\"]Not implemented|\b(?:todo|unimplemented)!\(", re.I),
        "Unfinished stub/TODO found; implement or track before shipping.",
    ),
    (
        "P2",
        "debug-leftover",
        re.compile(r"\b(?:console\.log\(|pdb\.set_trace\(|breakpoint\(|dbg!\()\b"),
        "Remove leftover debug statement or replace with structured logger.",
    ),
    (
        "P3",
        "narrator-comment",
        re.compile(r"^\s*(?:#|//)\s*(?:initialize|set|return|loop through|iterate over|create a new)\b", re.I),
        "Narrator comment restates syntax; delete or explain non-obvious why.",
    ),
]


@dataclass
class SlopFinding:
    severity: str
    surface: str
    rule: str
    location: str
    message: str


def scan_prose(path: Path, root: Path) -> list[SlopFinding]:
    findings: list[SlopFinding] = []
    rel = path.relative_to(root).as_posix()
    in_fence = False
    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for sev, rule_id, pat, msg in PROSE_RULES:
            if pat.search(line):
                findings.append(SlopFinding(sev, "prose", rule_id, f"{rel}:{lineno}", msg))
    return findings


def scan_code(path: Path, root: Path) -> list[SlopFinding]:
    findings: list[SlopFinding] = []
    rel = path.relative_to(root).as_posix()
    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        for sev, rule_id, pat, msg in CODE_RULES:
            if pat.search(line):
                findings.append(SlopFinding(sev, "code", rule_id, f"{rel}:{lineno}", msg))
    return findings


def scan_target(target: Path) -> list[SlopFinding]:
    findings: list[SlopFinding] = []
    files = [target] if target.is_file() else _walk_files(target, SKIP_DIRS)
    base = target.parent if target.is_file() else target
    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink() or p.stat().st_size > MAX_BYTES:
            continue
        ext = p.suffix.lower()
        if ext in PROSE_EXTS:
            findings.extend(scan_prose(p, base))
        elif ext in CODE_EXTS:
            findings.extend(scan_code(p, base))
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
    parser = argparse.ArgumentParser(description="Static craft checker for synthetic prose and code patterns.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    findings = scan_target(args.target)
    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Craft Check: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.surface}/{f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
