#!/usr/bin/env python3
"""audit_browser_storage.py: Zero-dependency static auditor for browser storage & offline sync hazards.

Inspects comment-stripped .js/.jsx/.ts/.tsx/.mjs/.cjs/.vue/.svelte/.html files to detect:
- P0: Sensitive auth tokens (`token`, `jwt`, `secret`, `refresh`, `apiKey`) written to localStorage/sessionStorage
- P1: `localStorage.setItem` / `sessionStorage.setItem` missing nearby `try/catch` (`QuotaExceededError` / `SecurityError` crash)
- P1: Unguarded `JSON.parse(localStorage.getItem(...))` / `sessionStorage.getItem(...)` without `try/catch`
- P1: `indexedDB.open(...)` missing an explicit integer version argument or missing `onversionchange` in the file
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
FRONT_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".html", ".htm"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

SECRET_STORAGE_RE = re.compile(
    r"\b(?:localStorage|sessionStorage)\.setItem\s*\(\s*['\"`][^'\"`]*(?:token|jwt|auth|secret|session|api[_-]?key|password|credential)[^'\"`]*['\"`]",
    re.I,
)
SET_ITEM_RE = re.compile(r"\b(?:localStorage|sessionStorage)\.setItem\s*\(")
UNSAFE_JSON_PARSE_STORAGE_RE = re.compile(
    r"\bJSON\.parse\s*\(\s*(?:window\.)?(?:localStorage|sessionStorage)\.getItem\s*\("
)
IDB_OPEN_RE = re.compile(r"\bindexedDB\.open\s*\(([^)]+)\)")


@dataclass
class BrowserStorageFinding:
    severity: str
    rule: str
    location: str
    message: str


def _strip_comments(source: str) -> str:
    source = re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m.group(0).count("\n"), source)
    return re.sub(r"(?m)(^|[^:\\])//.*$", r"\1", source)


def _has_enclosing_try(lines: list[str], idx: int, window: int = 12) -> bool:
    start = max(0, idx - window)
    end = min(len(lines), idx + window)
    chunk = "\n".join(lines[start:idx + 1])
    tail = "\n".join(lines[idx:end])
    return bool(re.search(r"\btry\s*\{", chunk) and re.search(r"\bcatch\b", tail))


def scan_file(path: Path, rel: str) -> list[BrowserStorageFinding]:
    findings: list[BrowserStorageFinding] = []
    text = _strip_comments(path.read_text(encoding="utf-8", errors="replace"))
    lines = text.splitlines()

    has_onversionchange = "onversionchange" in text or "versionchange" in text

    for i, line in enumerate(lines):
        loc = f"{rel}:{i + 1}"
        if SECRET_STORAGE_RE.search(line):
            findings.append(
                BrowserStorageFinding(
                    "P0",
                    "token-in-web-storage",
                    loc,
                    "Auth token/secret written to Web Storage (XSS-readable); store credentials in HttpOnly cookies instead.",
                )
            )
        if SET_ITEM_RE.search(line) and not _has_enclosing_try(lines, i):
            findings.append(
                BrowserStorageFinding(
                    "P1",
                    "unguarded-storage-write",
                    loc,
                    "Web Storage .setItem() without nearby try/catch throws on QuotaExceededError or restricted contexts.",
                )
            )
        if UNSAFE_JSON_PARSE_STORAGE_RE.search(line) and not _has_enclosing_try(lines, i):
            findings.append(
                BrowserStorageFinding(
                    "P1",
                    "unguarded-storage-json-parse",
                    loc,
                    "JSON.parse(storage.getItem(...)) without try/catch crashes on corrupt/legacy client blobs.",
                )
            )
        m_idb = IDB_OPEN_RE.search(line)
        if m_idb:
            args_txt = m_idb.group(1)
            if "," not in args_txt:
                findings.append(
                    BrowserStorageFinding(
                        "P1",
                        "idb-missing-explicit-version",
                        loc,
                        "indexedDB.open() missing explicit integer schema version argument.",
                    )
                )
            if not has_onversionchange:
                findings.append(
                    BrowserStorageFinding(
                        "P1",
                        "idb-missing-versionchange-close",
                        loc,
                        "indexedDB.open() file omits onversionchange handler to close stale connections during multi-tab upgrades.",
                    )
                )

    return findings


def scan_target(target: Path) -> list[BrowserStorageFinding]:
    files = [target] if target.is_file() else _walk_files(target, SKIP_DIRS)
    findings: list[BrowserStorageFinding] = []
    for p in files:
        if p.is_dir() or p.is_symlink() or any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        if p.suffix.lower() not in FRONT_EXTS:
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
    ap = argparse.ArgumentParser(description="Audit browser storage writes, JSON parsing, tokens, and IndexedDB upgrades.")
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
        print(f"Browser Storage Audit: {len(findings)} finding(s)")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
