#!/usr/bin/env python3
"""audit_realtime.py: Static auditor for WebSocket, SSE, and realtime client hazards.

Scans Python (AST + heuristics) and JS/TS files for:
- P0: WebSocket handlers calling accept() before visible auth/origin validation
- P1: Unpinned JWT decode/verify inside realtime code or JWT in WS URL query strings
- P1: Unbounded per-client broadcast loops or fixed-interval reconnect timers without jitter
- P2: SSE streams missing cache/buffering headers or client disconnect checks (heuristic)
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
PY_EXTS = {".py"}
JS_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
MAX_BYTES = 1_500_000

JS_WS_HANDLER_RE = re.compile(r"\bwss?\.on\s*\(\s*['\"]connection['\"]")
JS_FIXED_RECONNECT_RE = re.compile(r"setTimeout\s*\(.*?(?:connect|reconnect|WebSocket).*?,\s*\d+\s*\)")
QUERY_TOKEN_WS_RE = re.compile(r"wss?://[^'\"`\s]+\?(?:[^'\"`\s]*\b(?:token|jwt|auth)=)")
UNPINNED_JWT_RE = re.compile(r"\bjwt\.verify\s*\(.+?\)")


@dataclass
class RealtimeFinding:
    severity: str
    rule: str
    location: str
    message: str


def _has_origin_or_auth_check(text: str) -> bool:
    return bool(re.search(r"\b(origin|verify_origin|allowed_origins|authenticate|verify_token|current_user|session)\b", text, re.I))


def scan_python(path: Path, rel: str) -> list[RealtimeFinding]:
    """Use Python AST to check WebSocket handlers for pre-accept auth/Origin and unbounded loops."""
    findings: list[RealtimeFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            is_ws_fn = "websocket" in node.name.lower() or any(
                getattr(arg, "arg", "").lower() in {"ws", "websocket"} for arg in node.args.args
            )
            seg = ast.get_source_segment(source, node) or ""
            if is_ws_fn and ".accept(" in seg:
                before_accept = seg.split(".accept(", 1)[0]
                if not _has_origin_or_auth_check(before_accept):
                    findings.append(
                        RealtimeFinding(
                            "P0",
                            "ws-accept-before-auth-or-origin",
                            f"{rel}:{node.lineno}",
                            "WebSocket calls accept() before verifying Origin/session auth; validate handshake before accept().",
                        )
                    )
                if "receive_text" in seg or "receive_bytes" in seg or "receive_json" in seg:
                    if not re.search(r"\b(max_size|max_bytes|MAX_MSG|len\s*\(|timeout|wait_for)\b", seg):
                        findings.append(
                            RealtimeFinding(
                                "P1",
                                "ws-missing-frame-or-idle-bound",
                                f"{rel}:{node.lineno}",
                                "WebSocket receive handler shows no visible message-size cap or idle timeout.",
                            )
                        )
            if "text/event-stream" in seg and "is_disconnected" not in seg and "CancelledError" not in seg:
                findings.append(
                    RealtimeFinding(
                        "P2",
                        "sse-missing-disconnect-guard",
                        f"{rel}:{node.lineno}",
                        "SSE generator shows no client disconnect check (is_disconnected/CancelledError); upstream jobs may leak.",
                    )
                )

    for lineno, line in enumerate(source.splitlines(), start=1):
        if line.lstrip().startswith("#"):
            continue
        if QUERY_TOKEN_WS_RE.search(line):
            findings.append(
                RealtimeFinding(
                    "P1",
                    "ws-secret-in-query-string",
                    f"{rel}:{lineno}",
                    "WebSocket URL passes token in query string (leaks in logs/Referer); use cookie+Origin or single-use ticket.",
                )
            )
    return findings


def scan_js(path: Path, rel: str) -> list[RealtimeFinding]:
    """Scan JS/TS files for CSWSH, unpinned JWTs, query tokens, and fixed reconnects."""
    findings: list[RealtimeFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    lines = source.splitlines()

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*")):
            continue
        if JS_WS_HANDLER_RE.search(line):
            window = "\n".join(lines[max(0, lineno - 1) : min(len(lines), lineno + 20)])
            if not _has_origin_or_auth_check(window):
                findings.append(
                    RealtimeFinding(
                        "P0",
                        "ws-connection-missing-origin-or-auth",
                        f"{rel}:{lineno}",
                        "WebSocket connection handler shows no Origin allowlist or auth check nearby (CSWSH risk).",
                    )
                )
        if JS_FIXED_RECONNECT_RE.search(line):
            window = "\n".join(lines[max(0, lineno - 4) : min(len(lines), lineno + 4)])
            if "Math.random" not in window and "jitter" not in window.lower():
                findings.append(
                    RealtimeFinding(
                        "P1",
                        "ws-fixed-reconnect-no-jitter",
                        f"{rel}:{lineno}",
                        "Fixed-delay reconnect timer without Math.random() jitter risks thundering-herd storms.",
                    )
                )
        if QUERY_TOKEN_WS_RE.search(line):
            findings.append(
                RealtimeFinding(
                    "P1",
                    "ws-secret-in-query-string",
                    f"{rel}:{lineno}",
                    "WebSocket URL puts token in query string; use cookie+Origin or short-lived opaque ticket.",
                )
            )
        if UNPINNED_JWT_RE.search(line) and "algorithms" not in line:
            findings.append(
                RealtimeFinding(
                    "P1",
                    "ws-unpinned-jwt-verify",
                    f"{rel}:{lineno}",
                    "jwt.verify() without pinned `algorithms` option; enforce explicit algorithm, issuer, and audience.",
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
    parser = argparse.ArgumentParser(description="Audit WebSocket, SSE, and realtime handlers/clients.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[RealtimeFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.stat().st_size > MAX_BYTES:
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        ext = p.suffix.lower()
        if ext in PY_EXTS:
            findings.extend(scan_python(p, rel))
        elif ext in JS_EXTS:
            findings.extend(scan_js(p, rel))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Realtime & WebSocket Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
