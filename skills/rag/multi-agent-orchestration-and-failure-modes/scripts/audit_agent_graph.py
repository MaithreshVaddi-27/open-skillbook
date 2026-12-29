#!/usr/bin/env python3
"""audit_agent_graph.py: Pure-stdlib multi-agent orchestration graph auditor.

Checks declarative workflow JSON for:
  - P0: Unbounded SCC cycles lacking `max_hops`
  - P0: Overlapping mutable `writes` resources across parallel branches
  - P0: Retried non-idempotent side-effect nodes
  - P1: Worst-case retry * fanout amplification exceeding --max-amp (default 16)
  - P1: Nodes missing `timeout_s` bound

Zero third-party imports, zero network, zero dynamic code execution.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def _find_sccs(nodes: list[str], adj: dict[str, list[str]]) -> list[list[str]]:
    index = 0
    stack: list[str] = []
    on_stack: set[str] = set()
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    cycles: list[list[str]] = []

    def sc(v: str) -> None:
        nonlocal index
        indices[v] = index
        lowlink[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)
        for w in adj.get(v, ()):
            if w not in indices:
                sc(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or v in adj.get(v, ()):
                cycles.append(sorted(comp))

    for n in sorted(nodes):
        if n not in indices:
            sc(n)
    return cycles


def analyze_graph(data: dict[str, Any], max_amp: int) -> tuple[list[Finding], dict[str, Any]]:
    raw_nodes = data.get("nodes")
    if not isinstance(raw_nodes, list) or not raw_nodes:
        raise ValueError("Graph JSON must contain non-empty 'nodes' list")

    node_map: dict[str, dict[str, Any]] = {}
    for item in raw_nodes:
        if not isinstance(item, dict) or not item.get("id"):
            raise ValueError("Each node must be an object with 'id'")
        node_map[str(item["id"])] = item

    adj: dict[str, list[str]] = defaultdict(list)
    for edge in data.get("edges", []):
        if isinstance(edge, list) and len(edge) == 2:
            u, v = str(edge[0]), str(edge[1])
            adj[u].append(v)
            node_map.setdefault(u, {"id": u})
            node_map.setdefault(v, {"id": v})

    findings: list[Finding] = []
    max_hops = data.get("max_hops")
    has_hop_cap = isinstance(max_hops, int) and max_hops > 0
    for scc in _find_sccs(list(node_map.keys()), adj):
        if not has_hop_cap:
            findings.append(
                Finding("P0", "orchestration-cycle-no-bound", ",".join(scc), f"Cycle ({' <-> '.join(scc)}) lacks positive graph-level 'max_hops' bound.")
            )

    for nid, info in sorted(node_map.items()):
        retries = int(info.get("retries", 1))
        if retries > 1 and info.get("side_effect") and not info.get("idempotent", False):
            findings.append(
                Finding("P0", "non-idempotent-retried-side-effect", nid, f"Node '{nid}' retries {retries}x with side_effect=true and idempotent=false.")
            )
        if not info.get("timeout_s"):
            findings.append(
                Finding("P1", "missing-node-timeout", nid, f"Node '{nid}' omits explicit 'timeout_s' wall-clock deadline.")
            )

    for g_idx, group in enumerate(data.get("parallel_groups", [])):
        if not isinstance(group, list):
            continue
        owners: dict[str, list[str]] = defaultdict(list)
        for nid in group:
            info = node_map.get(str(nid), {})
            for res in info.get("writes", []):
                owners[str(res)].append(str(nid))
        for res, writers in sorted(owners.items()):
            if len(set(writers)) > 1:
                findings.append(
                    Finding(
                        "P0",
                        "parallel-write-race",
                        f"parallel_group:{g_idx}:{res}",
                        f"Parallel nodes {', '.join(sorted(set(writers)))} write overlapping resource '{res}'.",
                    )
                )

    # Worst-case amplification along simple paths (bounded depth)
    worst_amp = 1
    worst_path: list[str] = []

    def dfs(u: str, amp: int, path: list[str], seen: set[str]) -> None:
        nonlocal worst_amp, worst_path
        if amp > worst_amp:
            worst_amp = amp
            worst_path = list(path)
        if len(path) >= 12:
            return
        for v in adj.get(u, ()):
            if v in seen:
                continue
            info = node_map.get(v, {})
            mult = max(1, int(info.get("retries", 1))) * max(1, int(info.get("fanout", 1)))
            seen.add(v)
            path.append(v)
            dfs(v, min(amp * mult, 1_000_000), path, seen)
            path.pop()
            seen.remove(v)

    for nid, info in sorted(node_map.items()):
        mult = max(1, int(info.get("retries", 1))) * max(1, int(info.get("fanout", 1)))
        dfs(nid, mult, [nid], {nid})

    if worst_amp > max_amp:
        findings.append(
            Finding(
                "P1",
                "retry-amplification-blowup",
                "->".join(worst_path),
                f"Worst-case retry*fanout amplification is {worst_amp}x (> {max_amp}x limit).",
            )
        )

    return findings, {"node_count": len(node_map), "max_amplification": worst_amp, "worst_path": worst_path}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit multi-agent orchestration graph JSON.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--max-amp", type=int, default=16)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.input.is_file() or args.input.is_symlink():
        print(f"Error: graph file not found or symlink: {args.input}", file=sys.stderr)
        return 2
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Root JSON must be an object")
        findings, summary = analyze_graph(data, args.max_amp)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}, indent=2))
    else:
        print(f"Agent Graph Audit: {len(findings)} finding(s) | max_amp={summary['max_amplification']}x")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
