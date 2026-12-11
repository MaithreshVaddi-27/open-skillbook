#!/usr/bin/env python3
"""audit_resilient.py: Zero-dependency static auditor for unreliable retry/queue patterns.

Detects high-confidence resilience hazards in Python/JS/TS/Go/Java code:
- P1: Retry loop with no visible attempt bound or backoff nearby (unbounded retry)
- P2: Fixed sleep inside retrying code with no jitter/backoff signal nearby
- P2: Message publish/send with no idempotency, dedup, outbox, or inbox guard in the file
- P2: Message consumer/worker with no dead-letter/DLQ handling in the file
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
CODE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".java"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

RETRY_LOOP_RE = re.compile(r"(\bfor\s+attempt\b|\bwhile\b[^\n]*\bretr|\bretr\w*\s*(?:while|loop))", re.I)
WHILE_TRUE_RE = re.compile(r"\bwhile\s+True\s*:")
SLEEP_RE = re.compile(r"\b(?:time\.sleep\s*\(|Thread\.sleep\s*\(|setTimeout\s*\(|sleep\s*\()")
BOUND_RE = re.compile(r"max_?attempts?|max_?retries|MAX_RETR|attempts?\s*(?:<|<=|==|!=)|range\s*\(\s*\d+\s*\)|backoff", re.I)
JITTER_RE = re.compile(r"jitter|backoff|exponential", re.I)
PUBLISH_RE = re.compile(r"\b(?:publish|send_message|enqueue|produce|sendMessage|publishMessage)\s*\(")
IDEMPOTENCY_RE = re.compile(r"idempotenc|dedup|outbox|inbox", re.I)
CONSUMER_RE = re.compile(r"\b(?:consume|subscribe|process_message|handle_message|onMessage)\s*\(|@(?:app\.)?task\b|celery", re.I)
DLQ_RE = re.compile(r"dead.?letter|\bdlq\b", re.I)
RETRY_WORD_RE = re.compile(r"retr", re.I)


@dataclass
class ResilientFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[ResilientFinding]:
    """Scan a single source file for unbounded retries and unguarded messaging."""
    findings: list[ResilientFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    lowered = text.lower()
    has_retry_context = bool(RETRY_WORD_RE.search(text))

    def window(lineno: int, span: int = 8) -> str:
        return "\n".join(lines[max(0, lineno - span - 1): min(len(lines), lineno + span)])

    publish_flagged = False
    consumer_flagged = False
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "/*", "*")):
            continue

        # A bare `while True:` loop is a retry loop only when the body below it
        # shows exception handling plus a retry/sleep/attempt signal (not a server loop).
        win = window(lineno)
        below = "\n".join(lines[lineno - 1:min(len(lines), lineno + 6)])
        is_retry_loop = bool(RETRY_LOOP_RE.search(line)) or (
            bool(WHILE_TRUE_RE.search(line))
            and bool(re.search(r"\bexcept\b", below))
            and bool(re.search(r"sleep|retr|attempt", below, re.I))
        )
        if is_retry_loop and not BOUND_RE.search(win):
            findings.append(
                ResilientFinding(
                    "P1",
                    "unbounded-retry-loop",
                    f"{rel}:{lineno}",
                    "Retry loop shows no attempt bound (max attempts/retries or bounded range) nearby; add a cap plus backoff with jitter.",
                )
            )

        if has_retry_context and SLEEP_RE.search(line) and not JITTER_RE.search(window(lineno, 4)):
            findings.append(
                ResilientFinding(
                    "P2",
                    "fixed-sleep-retry-no-jitter",
                    f"{rel}:{lineno}",
                    "Fixed sleep in retrying code without visible jitter/backoff; use exponential backoff with jitter to avoid synchronized retries.",
                )
            )

        if not publish_flagged and PUBLISH_RE.search(line):
            publish_flagged = True
            if not IDEMPOTENCY_RE.search(text):
                findings.append(
                    ResilientFinding(
                        "P2",
                        "publish-without-idempotency-guard",
                        f"{rel}:{lineno}",
                        "Message publish/send with no idempotency key, dedup, outbox, or inbox pattern in this file; at-least-once delivery will duplicate side effects without one.",
                    )
                )

        if not consumer_flagged and CONSUMER_RE.search(line):
            consumer_flagged = True
            if not DLQ_RE.search(text):
                findings.append(
                    ResilientFinding(
                        "P2",
                        "consumer-without-dlq",
                        f"{rel}:{lineno}",
                        "Consumer/worker entry point with no dead-letter/DLQ handling in this file; poison messages need a bounded retry-then-DLQ path.",
                    )
                )

    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit retry loops and queue/message handling for unbounded or unguarded patterns.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else sorted(args.target.rglob("*"))
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[ResilientFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in CODE_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Resilient Workflows Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
