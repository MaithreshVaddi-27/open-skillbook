#!/usr/bin/env python3
"""check_lock_graph.py: Pure-stdlib lock-cycle detector, memory-ordering verifier & source scanner.

Subcommands:
  locks <graph.json> [--json]         Tarjan SCC deadlock cycle detection on lock edges.
  orderings <litmus.json> [--json]    Checks atomic publish/consume, store-buffer, and CAS ABA.
  audit-source <target> [--json]      Read-only scan of .rs/.c/.cc/.cpp/.h/.go concurrency hazards.

Zero network, zero dynamic code execution, pruned os.walk, skips symlinks and SELF_PATH.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "target"}
SELF_PATH = Path(__file__).resolve()
SRC_EXTS = {".rs", ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".go"}
MAX_BYTES = 1_500_000

RELAXED_RE = re.compile(r"\b(?:Ordering::Relaxed|memory_order_relaxed)\b")
CAS_RE = re.compile(r"\b(?:compare_exchange(?:_weak|_strong)?|compare_and_swap)\b")
TAG_RE = re.compile(r"\b(?:epoch|tag|version|gen|generation|hazard)\b", re.I)
FOR_LINE_RE = re.compile(r"^\s*for\b")
DEFER_UNLOCK_RE = re.compile(r"\bdefer\s+[A-Za-z0-9_.]+\.R?Unlock\s*\(")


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


def _find_cycles(adj: dict[str, set[str]]) -> list[list[str]]:
    """Tarjan SCC algorithm returning non-trivial SCCs (cycles)."""
    index = 0
    stack: list[str] = []
    on_stack: set[str] = set()
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    cycles: list[list[str]] = []

    nodes = sorted(set(adj.keys()) | {v for vs in adj.values() for v in vs})

    def strongconnect(v: str) -> None:
        nonlocal index
        indices[v] = index
        lowlink[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)
        for w in sorted(adj.get(v, ())):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            scc: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                scc.append(w)
                if w == v:
                    break
            if len(scc) > 1 or (v in adj.get(v, ())):
                cycles.append(sorted(scc))

    for n in nodes:
        if n not in indices:
            strongconnect(n)
    return cycles


def analyze_locks(data: dict[str, Any]) -> list[Finding]:
    adj: dict[str, set[str]] = defaultdict(set)
    if isinstance(data.get("edges"), list):
        for pair in data["edges"]:
            if isinstance(pair, list) and len(pair) == 2:
                adj[str(pair[0])].add(str(pair[1]))
    elif isinstance(data.get("events"), list):
        for ev in data["events"]:
            if not isinstance(ev, dict):
                continue
            acq = str(ev.get("acquires", ""))
            for held in ev.get("holds", []):
                if acq:
                    adj[str(held)].add(acq)
    else:
        raise ValueError("locks JSON must contain 'edges' or 'events'")

    findings: list[Finding] = []
    for scc in _find_cycles(adj):
        if len(scc) == 1:
            msg = f"Self-deadlock cycle on non-reentrant lock: {scc[0]} -> {scc[0]}"
        else:
            msg = f"Lock-order inversion cycle (deadlock risk): {' <-> '.join(scc)}"
        findings.append(Finding("P0", "deadlock-cycle", ",".join(scc), msg))
    return findings


def analyze_orderings(data: dict[str, Any]) -> list[Finding]:
    ops = data.get("operations")
    if not isinstance(ops, list) or not ops:
        raise ValueError("orderings JSON must contain non-empty 'operations' list")
    pattern = str(data.get("pattern", "")).lower()
    findings: list[Finding] = []

    stores_by_var: dict[str, list[dict[str, Any]]] = defaultdict(list)
    loads_by_var: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for idx, op in enumerate(ops):
        if not isinstance(op, dict):
            continue
        kind = str(op.get("op", "")).lower()
        var = str(op.get("var", f"v{idx}"))
        order = str(op.get("ordering", "relaxed")).lower()
        thread = str(op.get("thread", "T?"))
        payload = bool(op.get("non_atomic_payload", False))
        loc = f"{thread}:{var}:{kind}"

        if kind == "store":
            stores_by_var[var].append(op)
            if payload and order not in {"release", "acq_rel", "seq_cst"}:
                findings.append(Finding("P0", "missing-release-ordering", loc, f"Store ordering '{order}' cannot safely publish non-atomic payload; use release/seq_cst."))
        elif kind == "load":
            loads_by_var[var].append(op)
            if payload and order not in {"acquire", "acq_rel", "seq_cst"}:
                findings.append(Finding("P0", "missing-acquire-ordering", loc, f"Load ordering '{order}' cannot safely observe non-atomic payload; use acquire/seq_cst."))
        elif kind == "cas":
            if not op.get("aba_protected", False):
                findings.append(Finding("P1", "cas-aba-risk", loc, "CAS loop lacks ABA protection (tagged epoch/version, hazard pointers, or epoch reclamation)."))

    if pattern == "store-buffer":
        non_seq = [
            f"{op.get('thread', '?')}:{op.get('var', '?')}"
            for op in ops
            if str(op.get("op", "")).lower() in {"store", "load"} and str(op.get("ordering", "relaxed")).lower() != "seq_cst"
        ]
        if non_seq:
            findings.append(
                Finding("P1", "store-buffer-needs-seq-cst", ",".join(non_seq[:6]), "Store-buffering litmus pattern requires seq_cst ordering (or full fence) to prevent both threads reading stale 0.")
            )
    return findings


def audit_source(target: Path) -> list[Finding]:
    findings: list[Finding] = []
    files = [target] if target.is_file() else _walk_files(target)
    base = target.parent if target.is_file() else target
    for fp in files:
        if fp.resolve() == SELF_PATH or fp.is_symlink() or fp.suffix.lower() not in SRC_EXTS:
            continue
        try:
            if fp.stat().st_size > MAX_BYTES:
                continue
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = fp.relative_to(base).as_posix() if fp != base else fp.name
        has_tag = bool(TAG_RE.search(text))
        brace_depth = 0
        for_depths: list[int] = []
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.lstrip()
            if stripped.startswith(("//", "/*", "*")):
                continue
            if RELAXED_RE.search(line):
                findings.append(Finding("P1", "relaxed-atomic-review", f"{rel}:{lineno}", "Relaxed atomic ordering detected; verify it does not publish or observe non-atomic payload."))
            if CAS_RE.search(line) and not has_tag:
                findings.append(Finding("P1", "cas-aba-review", f"{rel}:{lineno}", "CAS operation without visible epoch/tag/hazard marker in file; verify ABA safety."))
            if fp.suffix.lower() == ".go":
                if FOR_LINE_RE.search(line) and "{" in line:
                    for_depths.append(brace_depth + 1)
                brace_depth += line.count("{") - line.count("}")
                while for_depths and brace_depth < for_depths[-1]:
                    for_depths.pop()
                if for_depths and DEFER_UNLOCK_RE.search(line):
                    findings.append(Finding("P1", "go-defer-unlock-in-loop", f"{rel}:{lineno}", "defer Unlock() inside Go loop holds mutex until enclosing function returns."))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lock-cycle detector and memory-ordering verifier.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("locks", "orderings", "audit-source"):
        p = sub.add_parser(name)
        p.add_argument("target", type=Path)
        p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.command in ("locks", "orderings"):
            if not args.target.is_file() or args.target.is_symlink():
                print(f"Error: input file not found or symlink: {args.target}", file=sys.stderr)
                return 2
            data = json.loads(args.target.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Root JSON must be an object")
            findings = analyze_locks(data) if args.command == "locks" else analyze_orderings(data)
        else:
            if not args.target.exists():
                print(f"Error: target not found: {args.target}", file=sys.stderr)
                return 2
            findings = audit_source(args.target)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Lock/Ordering Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
