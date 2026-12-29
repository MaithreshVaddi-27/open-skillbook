#!/usr/bin/env python3
"""audit_auth.py: Zero-dependency static auditor for auth, JWT, cookie, and token-compare hazards.

Flags:
- P0: JWT verification disabled (`verify_signature=False`, `verify: false`, `algorithms=['none']`)
- P0: Hardcoded signing/JWT secret literals
- P1: Weak cookie flags (`httpOnly: false`, `httponly=False`, `secure: false`, `secure=False`)
- P1: Non-constant-time equality (`==` / `===`) on HMAC/signature/reset-token variables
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
CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".go", ".rb", ".java", ".php"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P0",
        "jwt-verify-disabled",
        re.compile(r"verify_signature[\"']?\s*:\s*False|algorithms\s*=\s*\[[^\]]*[\"']none[\"']|jwt\.decode\([^)]*verify\s*[:=]\s*(?:False|false)", re.I),
        "JWT signature verification is disabled or allows alg='none'; verify signature and pin server algorithms.",
    ),
    (
        "P0",
        "hardcoded-auth-secret",
        re.compile(r"\b(?:JWT_SECRET|SESSION_SECRET|AUTH_SECRET|SIGNING_KEY)\b\s*[:=]\s*[\"'][^\"']{6,}[\"']"),
        "Hardcoded auth/JWT signing secret in source; load from environment or secret manager.",
    ),
    (
        "P1",
        "weak-cookie-flag",
        re.compile(r"['\"]?\b(?:httponly|httpOnly|secure)\b['\"]?\s*[:=]\s*(?:False|false)\b"),
        "Cookie disables HttpOnly or Secure; enable both in production unless explicitly scoped to local HTTP.",
    ),
    (
        "P1",
        "non-constant-time-compare",
        re.compile(r"\b(?:hmac|signature|sig|expected_sig|reset_token|api_key_hash|digest)\b\s*[!=]==?\s*\w+"),
        "Sensitive token/signature compared with `==`/`===`; use hmac.compare_digest or crypto.timingSafeEqual.",
    ),
]


@dataclass
class AuthFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[AuthFinding]:
    """Scan a source file for common auth implementation hazards."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[AuthFinding] = []
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "*")):
            continue
        for sev, rule_id, pat, msg in RULES:
            if pat.search(line):
                findings.append(AuthFinding(sev, rule_id, f"{rel}:{lineno}", msg))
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
    parser = argparse.ArgumentParser(description="Static auditor for auth, JWT, session cookie, and token compare hazards.")
    parser.add_argument("target", type=Path, help="File or source directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[AuthFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink() or p.suffix.lower() not in CODE_EXTS:
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Auth Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
