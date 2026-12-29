#!/usr/bin/env python3
"""audit_unicode_and_json_diffs.py: Pure-stdlib bidi, normalization, JSON & URL differential auditor.

Subcommands:
  scan <target> [--json]         Scans files for Trojan Source bidi overrides, zero-width chars,
                                 mid-file BOM, and duplicate/NFKC-colliding keys in .json files.
  check-json <file.json> [--json] Checks JSON for duplicate keys & NFKC/casefold key collisions.
  check-url <url> [--json]       Checks URL for backslash/userinfo/@/control parser differentials.

Zero third-party imports, zero network, zero dynamic code execution, pruned os.walk, skips symlinks.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
SELF_PATH = Path(__file__).resolve()
TEXT_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json", ".yaml", ".yml", ".md", ".txt", ".go", ".rs", ".java", ".c", ".h"}
MAX_BYTES = 2_000_000

BIDI_CONTROLS = {0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067, 0x2068, 0x2069, 0x061C}
ZERO_WIDTH = {0x200B, 0x200C, 0x200D, 0x200E, 0x200F}


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def _walk_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (cur_path / d).is_symlink())
        for name in sorted(names):
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out


def check_text_controls(text: str, rel: str) -> list[Finding]:
    findings: list[Finding] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for col, ch in enumerate(line, start=1):
            cp = ord(ch)
            if cp in BIDI_CONTROLS:
                findings.append(Finding("P0", "trojan-source-bidi", f"{rel}:{lineno}:{col}", f"Bidirectional control U+{cp:04X} detected (Trojan Source display-order risk)."))
            elif cp in ZERO_WIDTH:
                findings.append(Finding("P1", "invisible-zero-width-char", f"{rel}:{lineno}:{col}", f"Invisible zero-width character U+{cp:04X} detected."))
            elif cp == 0xFEFF and not (lineno == 1 and col == 1):
                findings.append(Finding("P1", "invisible-midfile-bom", f"{rel}:{lineno}:{col}", "Unexpected mid-file BOM U+FEFF detected."))
    return findings


def check_json_text(raw: str, rel: str) -> list[Finding]:
    findings: list[Finding] = []
    dup_seen: set[str] = set()
    fold_seen: set[tuple[str, str]] = set()

    def hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        seen_raw: set[str] = set()
        seen_fold: dict[str, str] = {}
        out: dict[str, Any] = {}
        for k, v in pairs:
            if k in seen_raw and k not in dup_seen:
                dup_seen.add(k)
                findings.append(Finding("P1", "json-duplicate-key", rel, f"Duplicate JSON object key '{k}' (first-wins vs last-wins parser differential)."))
            seen_raw.add(k)
            folded = unicodedata.normalize("NFKC", k).casefold()
            if folded in seen_fold and seen_fold[folded] != k:
                pair = (seen_fold[folded], k)
                if pair not in fold_seen:
                    fold_seen.add(pair)
                    findings.append(Finding("P2", "nfkc-casefold-collision", rel, f"Keys '{seen_fold[folded]}' and '{k}' collide under NFKC+casefold ('{folded}')."))
            else:
                seen_fold[folded] = k
            out[k] = v
        return out

    json.loads(raw, object_pairs_hook=hook)
    return findings


def check_url(raw_url: str) -> list[Finding]:
    findings: list[Finding] = []
    if any(ord(c) < 0x20 or ord(c) == 0x7F or c in " \t\r\n" for c in raw_url):
        findings.append(Finding("P1", "url-control-or-whitespace", "url", "URL contains ASCII control characters or whitespace."))
    if "\\" in raw_url:
        findings.append(Finding("P1", "url-backslash-differential", "url", "URL contains backslash '\\' (WHATWG vs urllib/proxy authority confusion)."))
    parsed = urlsplit(raw_url)
    if "@" in parsed.netloc:
        findings.append(Finding("P1", "url-userinfo-spoof", "url", f"URL netloc contains userinfo '@' ({parsed.netloc!r}); real host is '{parsed.hostname}'."))
    if parsed.hostname and any(ord(c) > 127 for c in parsed.hostname):
        findings.append(Finding("P2", "url-non-ascii-hostname", "url", f"Non-ASCII hostname '{parsed.hostname}'; convert to Punycode/IDNA before allowlist checks."))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Unicode bidi, normalization, JSON duplicate-key & URL differential scanner.")
    sub = parser.add_subparsers(dest="command", required=True)
    p_sc = sub.add_parser("scan")
    p_sc.add_argument("target", type=Path)
    p_sc.add_argument("--json", action="store_true")

    p_js = sub.add_parser("check-json")
    p_js.add_argument("input", type=Path)
    p_js.add_argument("--json", action="store_true")

    p_u = sub.add_parser("check-url")
    p_u.add_argument("url")
    p_u.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    findings: list[Finding] = []
    try:
        if args.command == "check-url":
            findings = check_url(args.url)
        elif args.command == "check-json":
            if not args.input.is_file() or args.input.is_symlink():
                print(f"Error: JSON file not found or symlink: {args.input}", file=sys.stderr)
                return 2
            raw = args.input.read_text(encoding="utf-8", errors="replace")
            findings.extend(check_text_controls(raw, args.input.name))
            findings.extend(check_json_text(raw, args.input.name))
        else:
            if not args.target.exists():
                print(f"Error: target not found: {args.target}", file=sys.stderr)
                return 2
            files = [args.target] if args.target.is_file() else _walk_files(args.target)
            base = args.target.parent if args.target.is_file() else args.target
            for fp in files:
                if fp.resolve() == SELF_PATH or fp.is_symlink() or fp.suffix.lower() not in TEXT_EXTS:
                    continue
                if fp.stat().st_size > MAX_BYTES:
                    continue
                raw = fp.read_text(encoding="utf-8", errors="replace")
                rel = fp.relative_to(base).as_posix() if fp != base else fp.name
                findings.extend(check_text_controls(raw, rel))
                if fp.suffix.lower() == ".json":
                    try:
                        findings.extend(check_json_text(raw, rel))
                    except json.JSONDecodeError:
                        findings.append(Finding("P2", "invalid-json", rel, "Could not parse JSON file for duplicate-key check."))
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Unicode/Parser Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
