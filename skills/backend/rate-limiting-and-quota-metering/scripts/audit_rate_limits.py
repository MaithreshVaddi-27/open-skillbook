#!/usr/bin/env python3
"""audit_rate_limits.py: Zero-dependency static auditor for rate-limiting and quota races.

Detects high-confidence distributed throttling & metering bugs in Python/JS/TS:
- P0: Naive `X-Forwarded-For` leftmost-element trust (`split(',')[0]`) enabling trivial IP bypass
- P0: HTTP 429 responses constructed without visible `Retry-After` header nearby
- P1: Single-process in-memory dict/Map rate limiter counters (`rate_limit* = {}` / `new Map()`)
- P1: Non-atomic credit/quota check-then-update patterns (`credits >` / `quota >=` without atomic SQL/Lua)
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
CODE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

XFF_SPOOF_RE = re.compile(r"x-forwarded-for[^;\n]*\.split\s*\(\s*['\"],['\"]\s*\)\s*\[\s*0\s*\]", re.I)
STATUS_429_RE = re.compile(r"(?:status(?:_code)?\s*[=:(]\s*429\b|\.status\s*\(\s*429\s*\)|HTTP_429_TOO_MANY_REQUESTS)")
INMEM_LIMITER_RE = re.compile(r"\b(?:rate_?limit\w*|ip_?counts?|throttle\w*|buckets?)\s*[:=]\s*(?:\{\s*\}|defaultdict\(|new\s+Map\s*\()", re.I)
QUOTA_CHECK_RE = re.compile(r"\b(?:credits|quota|remaining_tokens|usage_remaining)\s*(?:>|>=|<=|<)\s*\w+")


@dataclass
class RateLimitFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[RateLimitFinding]:
    """Scan a single source file for IP spoofing, in-memory limiters, missing Retry-After, and quota races."""
    findings: list[RateLimitFinding] = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "/*", "*")):
            continue

        if XFF_SPOOF_RE.search(line):
            findings.append(
                RateLimitFinding(
                    "P0",
                    "spoofable-xff-leftmost-ip",
                    f"{rel}:{lineno}",
                    "Trusting X-Forwarded-For.split(',')[0] allows trivial header spoofing to bypass rate limits.",
                )
            )

        if STATUS_429_RE.search(line):
            window = "\n".join(lines[max(0, lineno - 3) : min(len(lines), lineno + 6)])
            if "retry-after" not in window.lower():
                findings.append(
                    RateLimitFinding(
                        "P0",
                        "missing-retry-after-on-429",
                        f"{rel}:{lineno}",
                        "HTTP 429 response lacks Retry-After header for client backoff coordination.",
                    )
                )

        if INMEM_LIMITER_RE.search(line):
            findings.append(
                RateLimitFinding(
                    "P1",
                    "per-process-in-memory-limiter",
                    f"{rel}:{lineno}",
                    "Process-local dict/Map rate limiter breaks across multiple workers/pods and leaks unbounded memory without eviction.",
                )
            )

        if QUOTA_CHECK_RE.search(line):
            window = "\n".join(lines[lineno - 1 : min(len(lines), lineno + 12)])
            has_deduct = bool(re.search(r"\b(?:credits|quota|remaining_tokens|usage_remaining)\s*[-+]=", window))
            has_atomic = bool(re.search(r"\b(?:WHERE|FOR\s+UPDATE|evalsha|incrby|decrby|atomic)\b", window, re.I))
            if has_deduct and not has_atomic:
                findings.append(
                    RateLimitFinding(
                        "P1",
                        "non-atomic-quota-check-then-deduct",
                        f"{rel}:{lineno}",
                        "Quota check followed by in-memory/separate update risks concurrent overspend; use atomic SQL WHERE >= cost or Lua.",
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
    parser = argparse.ArgumentParser(description="Audit rate-limiting and quota-metering code for bypasses and races.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[RateLimitFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in CODE_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Rate Limit & Quota Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
