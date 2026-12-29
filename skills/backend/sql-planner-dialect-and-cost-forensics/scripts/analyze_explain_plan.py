#!/usr/bin/env python3
"""analyze_explain_plan.py: Pure-stdlib PostgreSQL JSON & SQLite query-plan forensics.

Usage:
  analyze_explain_plan.py <plan_file> [--dialect auto|postgres|sqlite] [--json]

Detects:
  - P0: Cardinality misestimates >= 100x (when max(est, actual) >= 10)
  - P1: Temp disk spills (Sort Space Type == Disk or Temp Written/Read Blocks > 0)
  - P1: Seq Scan >= 10,000 rows (or SQLite full table SCAN without index)
  - P1: Index Only Scan Heap Fetches > 10% of actual rows
  - P1: SQLite TEMP B-TREE FOR ORDER BY / GROUP BY

Zero third-party imports, zero network, zero dynamic code execution.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


SQLITE_SCAN_RE = re.compile(r"\bSCAN\s+(?:TABLE\s+)?(\S+)", re.I)


def _walk_pg_node(node: dict[str, Any], findings: list[Finding], hotspots: list[dict[str, Any]], path: str) -> float:
    ntype = str(node.get("Node Type", "Unknown"))
    rel = str(node.get("Relation Name", ""))
    label = f"{ntype}({rel})" if rel else ntype
    loc = f"{path}/{label}"

    loops = float(node.get("Actual Loops", 1.0) or 1.0)
    total_ms = float(node.get("Actual Total Time", 0.0) or 0.0) * loops
    children_ms = 0.0
    for idx, child in enumerate(node.get("Plans", []) if isinstance(node.get("Plans"), list) else []):
        if isinstance(child, dict):
            children_ms += _walk_pg_node(child, findings, hotspots, f"{loc}[{idx}]")

    excl_ms = max(0.0, total_ms - children_ms)
    est = float(node.get("Plan Rows", 0.0) or 0.0)
    actual = float(node.get("Actual Rows", 0.0) or 0.0)
    hotspots.append({
        "node": label,
        "location": loc,
        "exclusive_ms": round(excl_ms, 3),
        "plan_rows": est,
        "actual_rows": actual,
        "loops": loops,
    })

    if max(est, actual) >= 10.0:
        ratio = max(actual, 1.0) / max(est, 1.0)
        inv = max(est, 1.0) / max(actual, 1.0)
        worst = max(ratio, inv)
        if worst >= 100.0:
            findings.append(
                Finding("P0", "cardinality-misestimation", loc, f"Estimated {est:.0f} rows vs actual {actual:.0f} ({worst:.0f}x error); refresh ANALYZE / extended stats.")
            )

    if str(node.get("Sort Space Type", "")).lower() == "disk" or float(node.get("Temp Written Blocks", 0) or 0) > 0:
        findings.append(
            Finding("P1", "temp-disk-spill", loc, f"Node spilled to disk (Sort Space Type={node.get('Sort Space Type')}, Temp Written={node.get('Temp Written Blocks', 0)} blocks).")
        )

    if ntype == "Seq Scan" and actual * loops >= 10_000:
        findings.append(
            Finding("P1", "seq-scan-high-rows", loc, f"Seq Scan read {actual * loops:.0f} rows across {loops:.0f} loop(s); evaluate ESR index.")
        )

    if ntype == "Index Only Scan" and actual > 0:
        fetches = float(node.get("Heap Fetches", 0) or 0)
        if fetches / actual > 0.10:
            findings.append(
                Finding("P1", "index-only-heap-fetches", loc, f"Index Only Scan performed {fetches:.0f} heap fetches for {actual:.0f} rows (>10%); visibility map may need VACUUM.")
            )

    return total_ms


def analyze_postgres(raw: str) -> tuple[list[Finding], dict[str, Any]]:
    parsed = json.loads(raw)
    root_obj = parsed[0] if isinstance(parsed, list) and parsed else parsed
    if not isinstance(root_obj, dict) or not isinstance(root_obj.get("Plan"), dict):
        raise ValueError("Expected PostgreSQL EXPLAIN (FORMAT JSON) containing a 'Plan' object")
    findings: list[Finding] = []
    hotspots: list[dict[str, Any]] = []
    total_ms = _walk_pg_node(root_obj["Plan"], findings, hotspots, "root")
    hotspots.sort(key=lambda h: h["exclusive_ms"], reverse=True)
    return findings, {"dialect": "postgres", "total_ms": round(total_ms, 3), "top_hotspots": hotspots[:5]}


def analyze_sqlite(raw: str) -> tuple[list[Finding], dict[str, Any]]:
    findings: list[Finding] = []
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    for idx, line in enumerate(lines, start=1):
        upper = line.upper()
        if "SCAN " in upper and "USING INDEX" not in upper and "USING COVERING INDEX" not in upper and "CONSTANT ROW" not in upper:
            m = SQLITE_SCAN_RE.search(line)
            tbl = m.group(1) if m else "table"
            findings.append(Finding("P1", "sqlite-full-table-scan", f"line:{idx}", f"Full table SCAN on '{tbl}' without index: {line}"))
        if "USE TEMP B-TREE FOR ORDER BY" in upper or "USE TEMP B-TREE FOR GROUP BY" in upper:
            findings.append(Finding("P1", "sqlite-temp-btree", f"line:{idx}", f"Query uses temporary B-tree sort/group: {line}"))
    return findings, {"dialect": "sqlite", "lines": len(lines)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze PostgreSQL JSON or SQLite EXPLAIN plans.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--dialect", choices=("auto", "postgres", "sqlite"), default="auto")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.input.is_file() or args.input.is_symlink():
        print(f"Error: plan file not found or symlink: {args.input}", file=sys.stderr)
        return 2
    try:
        raw = args.input.read_text(encoding="utf-8", errors="replace")
        dialect = args.dialect
        if dialect == "auto":
            dialect = "postgres" if raw.lstrip().startswith(("[", "{")) else "sqlite"
        findings, summary = analyze_postgres(raw) if dialect == "postgres" else analyze_sqlite(raw)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}, indent=2))
    else:
        print(f"EXPLAIN Forensics ({summary['dialect']}): {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
