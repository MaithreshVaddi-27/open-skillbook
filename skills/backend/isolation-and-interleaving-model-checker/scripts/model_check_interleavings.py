#!/usr/bin/env python3
"""model_check_interleavings.py: Pure-stdlib Adya DSG cycle checker & bounded BFS interleaving explorer.

Subcommands:
  dsg <history.json> [--engine postgres|mysql|sqlite] [--isolation read-committed|repeatable-read|serializable] [--json]
  explore <model.json> [--max-states 50000] [--json]
  dialect-matrix [--json]

Exit codes:
  0 = no P0/P1 anomalies or invariant violations found within checked scope
  1 = P0/P1 anomaly cycle or invariant-violating interleaving trace found
  2 = invalid CLI usage or malformed model/history JSON

Safety: Zero dynamic code execution, shell calls, or network. Safety invariants use a strictly restricted AST evaluator.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

HARD_MAX_STATES = 200_000


@dataclass
class ConcurrencyFinding:
    severity: str
    rule: str
    location: str
    message: str
    trace: list[str]


DIALECT_MATRIX = {
    "postgres": {
        "read-committed": {"G0": False, "G1a": False, "G1b": False, "G1c": True, "P4_lost_update": True, "G2_item": True, "G2_phantom": True, "notes": "Each statement gets a new snapshot; FOR UPDATE re-evaluates WHERE on locked rows (Read Committed EPQ)."},
        "repeatable-read": {"G0": False, "G1a": False, "G1b": False, "G1c": False, "P4_lost_update": "40001_on_conflict", "G2_item": True, "G2_phantom": False, "notes": "Snapshot Isolation: prevents classic phantom reads, YET STILL ALLOWS write skew (G2-item) across disjoint rows!"},
        "serializable": {"G0": False, "G1a": False, "G1b": False, "G1c": False, "P4_lost_update": False, "G2_item": False, "G2_phantom": False, "notes": "SSI: prevents G0-G2 via rw-antidependency tracking; callers MUST retry SQLSTATE 40001 idempotently."},
    },
    "mysql-innodb": {
        "read-committed": {"G0": False, "G1a": False, "G1b": False, "G1c": True, "P4_lost_update": True, "G2_item": True, "G2_phantom": True, "notes": "No gap locks on most lookups; non-unique/range locks behave differently from RR."},
        "repeatable-read": {"G0": False, "G1a": False, "G1b": False, "G1c": False, "P4_lost_update": True, "G2_item": True, "G2_phantom": "prevented_on_locking_reads_with_gap_lock_deadlocks", "notes": "Plain SELECT reads snapshot (allows write skew); locking reads take next-key/gap locks (risks deadlock 1213)."},
        "serializable": {"G0": False, "G1a": False, "G1b": False, "G1c": False, "P4_lost_update": False, "G2_item": False, "G2_phantom": False, "notes": "Converts plain SELECTs to FOR SHARE; high lock contention and deadlock rate."},
    },
    "sqlite-wal": {
        "deferred": {"G0": False, "G1a": False, "G1b": False, "G1c": False, "P4_lost_update": "SQLITE_BUSY_immediate", "G2_item": False, "G2_phantom": False, "notes": "Single writer globally, BUT DEFERRED read->write upgrade fails immediately with SQLITE_BUSY ignoring busy_timeout!"},
        "immediate": {"G0": False, "G1a": False, "G1b": False, "G1c": False, "P4_lost_update": False, "G2_item": False, "G2_phantom": False, "notes": "Acquires RESERVED write lock up front; respects busy_timeout cleanly."},
    },
}


def _find_cycle_with_edge_filter(
    nodes: list[str],
    edges: list[tuple[str, str, str]],
    required_types: set[str] | None = None,
) -> list[tuple[str, str, str]] | None:
    """Find a directed cycle (preferring shortest) optionally containing at least one edge of `required_types`."""
    adj: dict[str, list[tuple[str, str]]] = {n: [] for n in nodes}
    for u, v, etype in edges:
        adj.setdefault(u, []).append((v, etype))
        adj.setdefault(v, [])

    # For each edge matching required_types, BFS shortest path from v back to u.
    seed_edges = [e for e in edges if required_types is None or e[2] in required_types]
    best: list[tuple[str, str, str]] | None = None
    for u, v, etype in seed_edges:
        if u == v:
            return [(u, v, etype)]
        q: deque[tuple[str, list[tuple[str, str, str]]]] = deque([(v, [(u, v, etype)])])
        seen: set[str] = {v}
        while q:
            cur, path = q.popleft()
            if best is not None and len(path) >= len(best):
                continue
            for nxt, nt in adj.get(cur, ()):
                if nxt == u:
                    cand = [*path, (cur, nxt, nt)]
                    if best is None or len(cand) < len(best):
                        best = cand
                    break
                if nxt not in seen:
                    seen.add(nxt)
                    q.append((nxt, [*path, (cur, nxt, nt)]))
    return best


def analyze_dsg(data: dict[str, Any], engine: str | None = None, isolation: str | None = None) -> dict[str, Any]:
    """Analyze a declarative SQL transaction history via Adya's DSG (wr/ww/rw edges)."""
    txs = data.get("transactions")
    if not isinstance(txs, list) or not txs:
        raise ValueError("History JSON must contain a non-empty `transactions` list")

    eff_engine = engine or str(data.get("engine") or "postgres").lower()
    eff_iso = isolation or str(data.get("isolation") or "repeatable-read").lower()

    status_map: dict[str, str] = {}
    tx_ids: list[str] = []
    # Track versions per key in write-order index
    write_orders: dict[str, list[tuple[str, Any]]] = {}
    reads: list[tuple[str, str, str | None, str]] = []  # (reader_tx, key, read_tx, op_type)
    pred_reads: list[tuple[str, str, set[str]]] = []  # (reader_tx, predicate_key, seen_txs)

    for tx in txs:
        tid = str(tx.get("id") or "")
        if not tid:
            raise ValueError("Each transaction needs a non-empty `id`")
        if tid in status_map:
            raise ValueError(f"Duplicate transaction id: {tid}")
        status_map[tid] = str(tx.get("status") or "committed").lower()
        tx_ids.append(tid)
        for op in tx.get("ops") or []:
            kind = str(op.get("op") or "").upper()
            key = str(op.get("key") or "")
            if kind == "W":
                write_orders.setdefault(key, []).append((tid, op.get("version")))
            elif kind == "R":
                reads.append((tid, key, op.get("read_tx"), "R"))
            elif kind == "PRED_R":
                seen = {str(x) for x in (op.get("read_txs") or [])}
                if op.get("read_tx"):
                    seen.add(str(op["read_tx"]))
                pred_reads.append((tid, key, seen))
            else:
                raise ValueError(f"Unsupported op `{kind}` in transaction {tid} (expected R, W, PRED_R)")

    edges: list[tuple[str, str, str]] = []
    edge_set: set[tuple[str, str, str]] = set()
    findings: list[ConcurrencyFinding] = []

    def add_edge(u: str, v: str, etype: str) -> None:
        if u != v and (u, v, etype) not in edge_set:
            edge_set.add((u, v, etype))
            edges.append((u, v, etype))

    # ww edges between sequential writes to the same key
    for key, seq in write_orders.items():
        for i in range(len(seq) - 1):
            t1, _ = seq[i]
            for j in range(i + 1, len(seq)):
                t2, _ = seq[j]
                if t1 != t2:
                    add_edge(t1, t2, "ww")

    # wr and rw anti-dependency edges
    for rtx, key, read_tx, _ in reads:
        seq = write_orders.get(key, [])
        if read_tx is not None:
            rt = str(read_tx)
            if status_map.get(rt) == "aborted":
                findings.append(ConcurrencyFinding(
                    "P0", "G1a-aborted-read", f"{rtx}:{key}",
                    f"Transaction `{rtx}` read key `{key}` written by aborted transaction `{rt}`.",
                    [f"{rt} W({key}) [ABORTED]", f"{rtx} R({key}) -> from {rt}"],
                ))
            if rt in status_map and rt != rtx:
                add_edge(rt, rtx, "wr")
            # G1b check: read_tx wrote an earlier version while also writing a later version on the same key
            idxs = [idx for idx, (wt, _) in enumerate(seq) if wt == rt]
            if len(idxs) >= 2:
                findings.append(ConcurrencyFinding(
                    "P0", "G1b-intermediate-read", f"{rtx}:{key}",
                    f"Transaction `{rtx}` may have observed an intermediate write of `{key}` from `{rt}`.",
                    [f"{rt} multiple W({key})", f"{rtx} R({key}) from {rt}"],
                ))
            # rw edges: any transaction writing key after read_tx's write
            last_idx = max(idxs) if idxs else -1
            for wt, _ in seq[last_idx + 1:]:
                if wt != rtx and wt != rt and status_map.get(wt) != "aborted":
                    add_edge(rtx, wt, "rw")
        else:
            # Read initial state (before all writes on this key) -> rw anti-dep to every committed writer
            for wt, _ in seq:
                if wt != rtx and status_map.get(wt) != "aborted":
                    add_edge(rtx, wt, "rw")

    # Predicate read rw anti-dependency edges (phantom / write-skew over COUNT/EXISTS/WHERE)
    for rtx, pkey, seen_txs in pred_reads:
        for wt, _ in write_orders.get(pkey, []):
            if wt != rtx and wt not in seen_txs and status_map.get(wt) != "aborted":
                add_edge(rtx, wt, "rw-pred")

    def fmt_cycle(cyc: list[tuple[str, str, str]]) -> list[str]:
        return [f"{u} --{t}--> {v}" for u, v, t in cyc]

    g0 = _find_cycle_with_edge_filter(tx_ids, [e for e in edges if e[2] == "ww"])
    if g0:
        findings.append(ConcurrencyFinding(
            "P0", "G0-dirty-write", eff_iso,
            "Dirty-write cycle (ww) detected across concurrent transactions.",
            fmt_cycle(g0),
        ))

    g1c = _find_cycle_with_edge_filter(tx_ids, [e for e in edges if e[2] in {"wr", "ww"}])
    if g1c and not g0:
        findings.append(ConcurrencyFinding(
            "P0", "G1c-circular-info-flow", eff_iso,
            "Circular information flow (wr/ww cycle) detected.",
            fmt_cycle(g1c),
        ))

    g2_pred = _find_cycle_with_edge_filter(tx_ids, edges, required_types={"rw-pred"})
    if g2_pred:
        findings.append(ConcurrencyFinding(
            "P0", "G2-phantom-or-write-skew", f"{eff_engine}:{eff_iso}",
            f"Predicate write-skew / phantom cycle (rw-pred) detected; PG/MySQL `{eff_iso}` allows this unless serialized or parent-locked.",
            fmt_cycle(g2_pred),
        ))

    g2_item = _find_cycle_with_edge_filter(tx_ids, edges, required_types={"rw"})
    if g2_item and not g2_pred:
        findings.append(ConcurrencyFinding(
            "P0", "G2-item-write-skew", f"{eff_engine}:{eff_iso}",
            f"Item anti-dependency cycle (G2-item / write skew) detected under `{eff_engine}:{eff_iso}`; upgrade to SERIALIZABLE (+40001 retry) or lock a shared row.",
            fmt_cycle(g2_item),
        ))

    return {
        "mode": "dsg",
        "engine": eff_engine,
        "isolation": eff_iso,
        "transactions": len(tx_ids),
        "edges": [{"from": u, "to": v, "type": t} for u, v, t in edges],
        "count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def _safe_eval_expr(expr_src: str, state: dict[str, Any], locals_map: dict[str, Any]) -> Any:
    """Evaluate a strictly restricted invariant/guard AST (zero eval/exec)."""
    tree = ast.parse(expr_src, mode="eval")

    def _eval(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id == "state":
                return state
            if node.id in locals_map:
                return locals_map[node.id]
            raise ValueError(f"Unknown identifier `{node.id}` in invariant/expr")
        if isinstance(node, ast.Subscript):
            obj = _eval(node.value)
            idx = _eval(node.slice)
            return obj[idx]
        if isinstance(node, ast.UnaryOp):
            val = _eval(node.operand)
            if isinstance(node.op, ast.Not):
                return not val
            if isinstance(node.op, ast.USub):
                return -val
            raise ValueError(f"Disallowed unary operator: {type(node.op).__name__}")
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                return all(_eval(v) for v in node.values)
            if isinstance(node.op, ast.Or):
                return any(_eval(v) for v in node.values)
            raise ValueError(f"Disallowed bool operator: {type(node.op).__name__}")
        if isinstance(node, ast.BinOp):
            left, right = _eval(node.left), _eval(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            raise ValueError(f"Disallowed binary operator: {type(node.op).__name__}")
        if isinstance(node, ast.Compare):
            left = _eval(node.left)
            for op, comp in zip(node.ops, node.comparators):
                right = _eval(comp)
                ok = (
                    (isinstance(op, ast.Eq) and left == right)
                    or (isinstance(op, ast.NotEq) and left != right)
                    or (isinstance(op, ast.Lt) and left < right)
                    or (isinstance(op, ast.LtE) and left <= right)
                    or (isinstance(op, ast.Gt) and left > right)
                    or (isinstance(op, ast.GtE) and left >= right)
                )
                if not ok:
                    return False
                left = right
            return True
        raise ValueError(f"Disallowed AST node in expression: {type(node).__name__}")

    return _eval(tree)


def explore_interleavings(model: dict[str, Any], max_states: int = 50_000) -> dict[str, Any]:
    """Bounded BFS interleaving explorer over declarative multi-actor models."""
    cap = min(max(1, max_states), HARD_MAX_STATES)
    init_state = dict(model.get("initial_state") or {})
    actors = model.get("actors")
    invariants = model.get("invariants") or []
    if not isinstance(actors, list) or not actors:
        raise ValueError("Model JSON requires non-empty `actors` list")
    if not isinstance(invariants, list) or not invariants:
        raise ValueError("Model JSON requires non-empty `invariants` list")

    actor_names = [str(a["name"]) for a in actors]
    actor_steps = [list(a.get("steps") or []) for a in actors]
    init_pcs = tuple(0 for _ in actors)
    init_locals = tuple({} for _ in actors)

    def freeze(state: dict[str, Any], pcs: tuple[int, ...], locs: tuple[dict[str, Any], ...]) -> tuple:
        return (
            tuple(sorted(state.items())),
            pcs,
            tuple(tuple(sorted(lm.items())) for lm in locs),
        )

    def check_invariants(state: dict[str, Any], pcs: tuple[int, ...], locs: tuple[dict[str, Any], ...]) -> str | None:
        all_done = all(pc >= len(actor_steps[i]) for i, pc in enumerate(pcs))
        for inv in invariants:
            when = str(inv.get("when") or "always").lower()
            if when == "terminal" and not all_done:
                continue
            expr = str(inv.get("expr") or "")
            if not _safe_eval_expr(expr, state, {"done": all_done}):
                return str(inv.get("name") or expr)
        return None

    start_key = freeze(init_state, init_pcs, init_locals)
    visited: set[tuple] = {start_key}
    queue: deque[tuple[dict[str, Any], tuple[int, ...], tuple[dict[str, Any], ...], list[str]]] = deque([
        (init_state, init_pcs, init_locals, [])
    ])
    findings: list[ConcurrencyFinding] = []
    truncated = False

    while queue:
        state, pcs, locs, trace = queue.popleft()
        violated = check_invariants(state, pcs, locs)
        if violated is not None:
            findings.append(ConcurrencyFinding(
                "P0", "invariant-violated", violated,
                f"Interleaving trace violates invariant `{violated}` in {len(trace)} step(s).",
                trace,
            ))
            break

        for ai, steps in enumerate(actor_steps):
            pc = pcs[ai]
            if pc >= len(steps):
                continue
            step = steps[pc]
            op = str(step.get("op") or "").lower()
            next_state = dict(state)
            next_locs = [dict(lm) for lm in locs]
            cur_loc = next_locs[ai]
            next_pc = pc + 1
            desc = f"{actor_names[ai]}[{pc}]:{op}"

            if op == "read":
                key, dst = str(step["key"]), str(step["into"])
                val = next_state.get(key)
                cur_loc[dst] = val
                desc = f"{actor_names[ai]}: R({key}) -> {dst}={val!r}"
            elif op == "write":
                key = str(step["key"])
                val = _safe_eval_expr(str(step["expr"]), next_state, cur_loc) if "expr" in step else step.get("value")
                next_state[key] = val
                desc = f"{actor_names[ai]}: W({key}={val!r})"
            elif op == "fence_write":
                # Writes only if supplied token >= stored fence key
                key = str(step["key"])
                fence_key = str(step["fence_key"])
                tok = _safe_eval_expr(str(step["token_expr"]), next_state, cur_loc)
                cur_fence = next_state.get(fence_key, 0)
                if tok >= cur_fence:
                    val = _safe_eval_expr(str(step["expr"]), next_state, cur_loc) if "expr" in step else step.get("value")
                    next_state[fence_key] = tok
                    next_state[key] = val
                    desc = f"{actor_names[ai]}: FENCE_W({key}={val!r}, tok={tok} >= {cur_fence})"
                else:
                    desc = f"{actor_names[ai]}: FENCE_REJECT({key}, tok={tok} < {cur_fence})"
            elif op == "cas":
                key = str(step["key"])
                expected = _safe_eval_expr(str(step["expect_expr"]), next_state, cur_loc) if "expect_expr" in step else step.get("expect")
                new_val = _safe_eval_expr(str(step["expr"]), next_state, cur_loc) if "expr" in step else step.get("value")
                if next_state.get(key) == expected:
                    next_state[key] = new_val
                    if "ok_into" in step:
                        cur_loc[str(step["ok_into"])] = True
                    desc = f"{actor_names[ai]}: CAS({key}: {expected!r}->{new_val!r}) OK"
                else:
                    if "ok_into" in step:
                        cur_loc[str(step["ok_into"])] = False
                    desc = f"{actor_names[ai]}: CAS({key}: != {expected!r}) MISS"
            elif op == "branch_stop":
                cond = bool(_safe_eval_expr(str(step["cond"]), next_state, cur_loc))
                if cond:
                    next_pc = len(steps)
                    desc = f"{actor_names[ai]}: STOP ({step['cond']})"
                else:
                    desc = f"{actor_names[ai]}: CONTINUE ({step['cond']})"
            else:
                raise ValueError(f"Unsupported actor step op `{op}` for actor {actor_names[ai]}")

            next_pcs = list(pcs)
            next_pcs[ai] = next_pc
            tup_pcs = tuple(next_pcs)
            tup_locs = tuple(next_locs)
            key_state = freeze(next_state, tup_pcs, tup_locs)
            if key_state not in visited:
                if len(visited) >= cap:
                    truncated = True
                    break
                visited.add(key_state)
                queue.append((next_state, tup_pcs, tup_locs, [*trace, desc]))
        if truncated:
            break

    return {
        "mode": "explore",
        "actors": actor_names,
        "states_explored": len(visited),
        "max_states": cap,
        "bounded_complete": not truncated,
        "count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_dsg = sub.add_parser("dsg", help="Check SQL transaction history for Adya G0-G2 anomaly cycles.")
    p_dsg.add_argument("history", type=Path)
    p_dsg.add_argument("--engine", default=None)
    p_dsg.add_argument("--isolation", default=None)
    p_dsg.add_argument("--json", action="store_true")

    p_exp = sub.add_parser("explore", help="Bounded BFS interleaving explorer for multi-actor models.")
    p_exp.add_argument("model", type=Path)
    p_exp.add_argument("--max-states", type=int, default=50_000)
    p_exp.add_argument("--json", action="store_true")

    p_mat = sub.add_parser("dialect-matrix", help="Print PG/MySQL/SQLite isolation anomaly matrix.")
    p_mat.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "dialect-matrix":
            result = {"mode": "dialect-matrix", "matrix": DIALECT_MATRIX, "count": 0, "findings": []}
            exit_code = 0
        elif args.cmd == "dsg":
            if not args.history.is_file():
                raise FileNotFoundError(f"History file not found: {args.history}")
            result = analyze_dsg(json.loads(args.history.read_text(encoding="utf-8")), args.engine, args.isolation)
            exit_code = 1 if any(f["severity"] in {"P0", "P1"} for f in result["findings"]) else 0
        else:
            if not args.model.is_file():
                raise FileNotFoundError(f"Model file not found: {args.model}")
            result = explore_interleavings(json.loads(args.model.read_text(encoding="utf-8")), args.max_states)
            exit_code = 1 if any(f["severity"] in {"P0", "P1"} for f in result["findings"]) else 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(result, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
