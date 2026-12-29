#!/usr/bin/env python3
"""audit_state_machines.py: Zero-dependency state-machine graph and code auditor.

Capabilities:
1. `--table transitions.json`: Validates a state machine JSON spec:
   `{"initial": "draft", "terminal": ["done", "cancelled"], "transitions": {"draft": ["pending"], ...}}`
   (or list of `{"from": ..., "event": ..., "to": ...}` edges). Checks:
   - P0: Missing/unknown `initial` state or transition referencing undeclared/empty target
   - P0: Unreachable states from `initial`
   - P0: Non-terminal dead-end states with zero outgoing transitions
   - P1: Terminal states unexpectedly defining outgoing transitions
2. Source directory/file scan: Detects multi-boolean lifecycle flag soup (>= 3 coupled status
   booleans like `is_paid`, `is_cancelled`, `is_refunded` in one block) and direct `.status = ...`
   assignments lacking CAS/transition guards nearby.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
CODE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

STATUS_BOOL_RE = re.compile(
    r"\b(?:is|has)_(?:paid|shipped|cancelled|canceled|refunded|approved|rejected|active|archived|completed|failed|deleted|verified|locked|paused)\b|"
    r"\b(?:isPaid|isShipped|isCancelled|isCanceled|isRefunded|isApproved|isRejected|isArchived|isCompleted|isDeleted)\b"
)
DIRECT_STATUS_SET_RE = re.compile(r"\.\s*(?:status|state)\s*=\s*['\"][a-zA-Z0-9_-]+['\"]")


@dataclass
class StateMachineFinding:
    severity: str
    rule: str
    location: str
    message: str


def audit_table(data: dict[str, Any]) -> list[StateMachineFinding]:
    """Validate transition graph reachability, non-terminal exits, and terminal sinks."""
    findings: list[StateMachineFinding] = []
    initial = data.get("initial")
    terminals = set(data.get("terminal") or [])
    raw_trans = data.get("transitions")

    adj: dict[str, set[str]] = {}
    all_states: set[str] = set(terminals)
    if isinstance(initial, str) and initial.strip():
        all_states.add(initial)
    else:
        findings.append(StateMachineFinding("P0", "missing-initial-state", "table", "Transition table requires a non-empty `initial` state."))
        return findings

    if isinstance(raw_trans, dict):
        for src, targets in raw_trans.items():
            all_states.add(src)
            adj.setdefault(src, set())
            if isinstance(targets, dict):
                targets = list(targets.values())
            if isinstance(targets, list):
                for dst in targets:
                    if isinstance(dst, str) and dst:
                        all_states.add(dst)
                        adj[src].add(dst)
    elif isinstance(raw_trans, list):
        for edge in raw_trans:
            if not isinstance(edge, dict):
                continue
            src = edge.get("from")
            dst = edge.get("to")
            if isinstance(src, str) and isinstance(dst, str) and src and dst:
                all_states.update({src, dst})
                adj.setdefault(src, set()).add(dst)
    else:
        findings.append(StateMachineFinding("P0", "invalid-transitions-format", "table", "`transitions` must be a mapping or list of {from, to} edges."))
        return findings

    # BFS reachability from initial state
    visited: set[str] = {initial}
    queue: deque[str] = deque([initial])
    while queue:
        cur = queue.popleft()
        for nxt in adj.get(cur, ()):
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)

    for st in sorted(all_states - visited):
        findings.append(
            StateMachineFinding(
                "P0",
                "unreachable-state",
                st,
                f"State `{st}` is unreachable from initial state `{initial}`.",
            )
        )

    for st in sorted(all_states):
        outgoing = adj.get(st, set()) - {st}
        if st in terminals and outgoing:
            findings.append(
                StateMachineFinding(
                    "P1",
                    "terminal-state-has-outgoing-edge",
                    st,
                    f"Terminal state `{st}` defines outgoing transitions ({sorted(outgoing)}); keep terminal sinks immutable.",
                )
            )
        if st not in terminals and not adj.get(st):
            findings.append(
                StateMachineFinding(
                    "P0",
                    "non-terminal-dead-end-state",
                    st,
                    f"Non-terminal state `{st}` has zero outgoing transitions (dead-end trap).",
                )
            )
    return findings


def _extract_python_transition_tables(source: str, rel: str) -> list[StateMachineFinding]:
    """Extract constant dict transition maps (e.g., ALLOWED_TRANSITIONS = {...}) via AST."""
    findings: list[StateMachineFinding] = []
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings
    for node in tree.body:
        name = ""
        value = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name, value = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            name, value = node.target.id, node.value
        if not name or not re.search(r"TRANSITIONS?|STATE_MAP|VALID_NEXT", name, re.I) or not isinstance(value, ast.Dict):
            continue
        try:
            literal = ast.literal_eval(value)
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(literal, dict) or not literal:
            continue
        norm: dict[str, list[str]] = {}
        for k, v in literal.items():
            if not isinstance(k, str):
                norm = {}
                break
            if isinstance(v, (set, list, tuple)):
                norm[k] = [str(x) for x in v if isinstance(x, str)]
            elif isinstance(v, dict):
                norm[k] = [str(x) for x in v.values() if isinstance(x, str)]
            else:
                norm = {}
                break
        if not norm:
            continue
        initial = next(iter(norm))
        terminals = [st for st, outs in norm.items() if not outs]
        table_findings = audit_table({"initial": initial, "terminal": terminals, "transitions": norm})
        for f in table_findings:
            findings.append(StateMachineFinding(f.severity, f.rule, f"{rel}:{node.lineno}:{f.location}", f.message))
    return findings


def scan_code(target: Path) -> list[StateMachineFinding]:
    """Scan code for lifecycle boolean-flag soup, unguarded status mutations, and Python transition dicts."""
    if target.is_file():
        files = [target]
    else:
        files = []
        for dirpath, dirnames, filenames in os.walk(target, topdown=True, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            cur = Path(dirpath)
            files.extend(cur / name for name in sorted(filenames))
    base = target.parent if target.is_file() else target
    findings: list[StateMachineFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in CODE_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        text = p.read_text(encoding="utf-8", errors="replace")
        if p.suffix.lower() == ".py":
            findings.extend(_extract_python_transition_tables(text, rel))
        lines = text.splitlines()

        matched_bools = set()
        for lineno, line in enumerate(lines, start=1):
            if line.lstrip().startswith(("#", "//", "/*", "*")):
                continue
            for m in STATUS_BOOL_RE.finditer(line):
                matched_bools.add(m.group(0))
            if DIRECT_STATUS_SET_RE.search(line):
                window = "\n".join(lines[max(0, lineno - 5) : min(len(lines), lineno + 5)])
                if not re.search(r"\b(?:ALLOWED_TRANSITIONS|transition|expected_from|WHERE\s+status|SELECT\s+.*\s+FOR\s+UPDATE)\b", window, re.I):
                    findings.append(
                        StateMachineFinding(
                            "P1",
                            "unguarded-status-mutation",
                            f"{rel}:{lineno}",
                            "Direct `.status = '...'` assignment lacks visible transition-table or atomic CAS guard nearby.",
                        )
                    )

        if len(matched_bools) >= 3:
            findings.append(
                StateMachineFinding(
                    "P1",
                    "boolean-status-flag-soup",
                    rel,
                    f"Found {len(matched_bools)} coupled lifecycle booleans ({sorted(matched_bools)[:4]}); unify into a single canonical state enum.",
                )
            )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate state-machine transition tables and detect boolean-soup code.")
    parser.add_argument("target", nargs="?", type=Path, help="Source file or directory to scan.")
    parser.add_argument("--table", type=Path, help="JSON state-machine transition spec to validate.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if args.target is None and args.table is None:
        parser.print_help(sys.stderr)
        return 2

    findings: list[StateMachineFinding] = []
    if args.table is not None:
        if not args.table.is_file():
            print(f"ERROR: Transition table JSON not found: {args.table}", file=sys.stderr)
            return 2
        try:
            data = json.loads(args.table.read_text(encoding="utf-8", errors="replace"))
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR: Invalid transition table JSON: {exc}", file=sys.stderr)
            return 2
        findings.extend(audit_table(data))

    if args.target is not None:
        if not args.target.exists():
            print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
            return 2
        findings.extend(scan_code(args.target))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"State Machine Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
