#!/usr/bin/env python3
"""scan_conflict_markers.py: Zero-dependency detector for unresolved git conflict markers
and leftover merge backup files (`.orig`).

Scans source, config, and documentation files for:
- P0: Unresolved standard/diff3 conflict markers (`<<<<<<<`, `|||||||`, `=======`, `>>>>>>>`)
- P1: Stray merge backup artifacts (`*.orig`, `*_BACKUP_*`, `*_BASE_*`, `*_LOCAL_*`, `*_REMOTE_*`)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
MAX_BYTES = 2_000_000
SELF_PATH = Path(__file__).resolve()

CONFLICT_OPEN_RE = re.compile(r"^<{7}(?:\s|$)")
CONFLICT_BASE_RE = re.compile(r"^\|{7}(?:\s|$)")
CONFLICT_SEP_RE = re.compile(r"^={7}$")
CONFLICT_CLOSE_RE = re.compile(r"^>{7}(?:\s|$)")
MERGE_TEMP_NAME_RE = re.compile(r"(?:\.orig$|_(?:BACKUP|BASE|LOCAL|REMOTE)_\d+)")


@dataclass
class ConflictFinding:
    severity: str
    rule: str
    location: str
    message: str


def _is_binary_bytes(sample: bytes) -> bool:
    return b"\x00" in sample


def scan_target(target: Path) -> list[ConflictFinding]:
    """Scan workspace for git conflict markers and stray merge artifacts."""
    files = [target] if target.is_file() else _walk_files(target, SKIP_DIRS)
    base = target.parent if target.is_file() else target
    findings: list[ConflictFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        if MERGE_TEMP_NAME_RE.search(p.name):
            findings.append(
                ConflictFinding(
                    "P1",
                    "stray-merge-artifact",
                    rel,
                    "Leftover git mergetool backup/temp file; clean up after verifying resolution.",
                )
            )
            continue
        if p.stat().st_size > MAX_BYTES:
            continue
        raw = p.read_bytes()
        if _is_binary_bytes(raw[:2048]):
            continue
        lines = raw.decode("utf-8", errors="replace").splitlines()
        for lineno, line in enumerate(lines, start=1):
            if CONFLICT_OPEN_RE.match(line) or CONFLICT_BASE_RE.match(line) or CONFLICT_CLOSE_RE.match(line):
                findings.append(
                    ConflictFinding(
                        "P0",
                        "unresolved-conflict-marker",
                        f"{rel}:{lineno}",
                        f"Found unresolved git conflict marker (`{line[:7]}`).",
                    )
                )
            elif CONFLICT_SEP_RE.match(line):
                window = lines[max(0, lineno - 15) : min(len(lines), lineno + 15)]
                if any(CONFLICT_OPEN_RE.match(w) or CONFLICT_CLOSE_RE.match(w) for w in window):
                    findings.append(
                        ConflictFinding(
                            "P0",
                            "unresolved-conflict-separator",
                            f"{rel}:{lineno}",
                            "Found unresolved git conflict `=======` separator inside conflicted block.",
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
    parser = argparse.ArgumentParser(description="Scan workspace for unresolved git conflict markers and .orig artifacts.")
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
        print(f"Git Conflict Marker Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
