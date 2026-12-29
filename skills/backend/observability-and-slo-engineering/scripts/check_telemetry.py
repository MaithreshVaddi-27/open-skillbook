#!/usr/bin/env python3
"""check_telemetry.py: Static auditor for telemetry secret leaks and high-cardinality metric labels.

Scans source files (Python/JS/TS/Go) for:
- P0: logging calls passing raw sensitive fields/objects (headers, cookies, passwords, tokens, request body)
- P1: Prometheus/OTel metric label declarations containing unbounded IDs (user_id, request_id, trace_id, email, ip)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests"}
CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rb", ".java"}
MAX_BYTES = 1_500_000

LOG_CALL_RE = re.compile(r"\b(?:logger|log|logging|console|slog|zap\.\w+)\.(?:debug|info|warn|warning|error|exception|log)\s*\(")
SENSITIVE_LOG_RE = re.compile(
    r"\b(?:request\.headers|req\.headers|request\.cookies|req\.cookies|req\.body|request\.body|authorization|cookie|password|passwd|api_key|secret_key|access_token|refresh_token)\b",
    re.I,
)

METRIC_DECL_RE = re.compile(r"\b(?:Counter|Gauge|Histogram|Summary|prometheus\.New\w+|meter\.create_\w+)\s*\(")
HIGH_CARDINALITY_LABEL_RE = re.compile(
    r"['\"](?:user_id|userId|account_id|accountId|request_id|requestId|trace_id|traceId|session_id|sessionId|email|client_ip|remote_addr|raw_url)['\"]"
)


@dataclass
class TelemetryFinding:
    severity: str
    rule: str
    location: str
    message: str


def _call_slice(lines: list[str], start_idx: int, col: int) -> str:
    """Collect text from a call opening '(' up to its matching ')' (bounded to 12 lines)."""
    chunk = "\n".join(lines[start_idx : min(len(lines), start_idx + 12)])
    open_pos = chunk.find("(", col)
    if open_pos == -1:
        return lines[start_idx]
    depth = 0
    for idx in range(open_pos, len(chunk)):
        ch = chunk[idx]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return chunk[open_pos : idx + 1]
    return chunk


def scan_file(path: Path, root: Path) -> list[TelemetryFinding]:
    """Audit a single source file for telemetry hygiene hazards."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[TelemetryFinding] = []

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "*")):
            continue

        log_match = LOG_CALL_RE.search(line)
        if log_match and SENSITIVE_LOG_RE.search(_call_slice(lines, lineno - 1, log_match.start())):
            findings.append(
                TelemetryFinding(
                    "P0",
                    "sensitive-log-field",
                    f"{rel}:{lineno}",
                    "Log call references sensitive field (headers/cookies/password/token/body); allowlist & redact first.",
                )
            )

        metric_match = METRIC_DECL_RE.search(line)
        labels_pos = line.find(".labels(")
        if metric_match or labels_pos != -1 or "labelnames=" in line or "labelNames:" in line:
            col = metric_match.start() if metric_match else (labels_pos if labels_pos != -1 else 0)
            expr = _call_slice(lines, lineno - 1, col) if (metric_match or labels_pos != -1) else line
            match = HIGH_CARDINALITY_LABEL_RE.search(expr)
            if match:
                findings.append(
                    TelemetryFinding(
                        "P1",
                        "high-cardinality-metric-label",
                        f"{rel}:{lineno}",
                        f"Unbounded label {match.group(0)} in metric definition; move to logs/traces or use low-cardinality enum.",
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
    parser = argparse.ArgumentParser(description="Lint logs and metrics for secret exposure and label cardinality traps.")
    parser.add_argument("target", type=Path, help="File or source directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[TelemetryFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink() or p.suffix.lower() not in CODE_EXTS:
            continue
        if p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Telemetry Check: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
