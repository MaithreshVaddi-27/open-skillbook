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
import ast
import json
import os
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
RETRY_WORD_RE = re.compile(r"\bretr(?:y|ying|ied|ies)\b", re.I)


@dataclass
class ResilientFinding:
    severity: str
    rule: str
    location: str
    message: str


def _iter_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(target, topdown=True, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        for name in sorted(filenames):
            out.append(cur / name)
    return out


def _python_scope_spans(text: str) -> list[tuple[int, int]]:
    """Return 1-indexed (start_line, end_line) spans for Python functions."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    spans: list[tuple[int, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.end_lineno:
            spans.append((node.lineno, node.end_lineno))
    return spans


def scan_file(path: Path, root: Path) -> list[ResilientFinding]:
    """Scan a single source file for unbounded retries and unguarded messaging."""
    findings: list[ResilientFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    py_spans = _python_scope_spans(text) if path.suffix.lower() == ".py" else []

    def window(lineno: int, span: int = 8) -> str:
        return "\n".join(lines[max(0, lineno - span - 1): min(len(lines), lineno + span)])

    def scope_text(lineno: int) -> str:
        matching = [sp for sp in py_spans if sp[0] <= lineno <= sp[1]]
        if matching:
            start, end = min(matching, key=lambda sp: sp[1] - sp[0])
            return "\n".join(lines[start - 1:end])
        return "\n".join(lines[max(0, lineno - 15):min(len(lines), lineno + 15)])

    publish_flagged: set[int] = set()
    consumer_flagged: set[int] = set()
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "/*", "*")):
            continue

        win = window(lineno)
        scoped = scope_text(lineno)
        below = "\n".join(lines[lineno - 1:min(len(lines), lineno + 6)])
        is_retry_loop = bool(RETRY_LOOP_RE.search(line)) or (
            bool(WHILE_TRUE_RE.search(line))
            and bool(re.search(r"\bexcept\b", below))
            and bool(re.search(r"sleep|\bretr(?:y|ying|ied|ies)\b|attempt", below, re.I))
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

        if SLEEP_RE.search(line) and RETRY_WORD_RE.search(scoped) and not JITTER_RE.search(window(lineno, 4)):
            findings.append(
                ResilientFinding(
                    "P2",
                    "fixed-sleep-retry-no-jitter",
                    f"{rel}:{lineno}",
                    "Fixed sleep in retrying code without visible jitter/backoff; use exponential backoff with jitter to avoid synchronized retries.",
                )
            )

        scope_id = hash(scoped)
        if PUBLISH_RE.search(line) and scope_id not in publish_flagged:
            if not IDEMPOTENCY_RE.search(scoped):
                publish_flagged.add(scope_id)
                findings.append(
                    ResilientFinding(
                        "P2",
                        "publish-without-idempotency-guard",
                        f"{rel}:{lineno}",
                        "Message publish/send with no idempotency key, dedup, outbox, or inbox pattern in the enclosing scope; at-least-once delivery will duplicate side effects without one.",
                    )
                )

        if CONSUMER_RE.search(line) and scope_id not in consumer_flagged:
            if not DLQ_RE.search(scoped):
                consumer_flagged.add(scope_id)
                findings.append(
                    ResilientFinding(
                        "P2",
                        "consumer-without-dlq",
                        f"{rel}:{lineno}",
                        "Consumer/worker entry point with no dead-letter/DLQ handling in the enclosing scope; poison messages need a bounded retry-then-DLQ path.",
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

    files = _iter_files(args.target)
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
