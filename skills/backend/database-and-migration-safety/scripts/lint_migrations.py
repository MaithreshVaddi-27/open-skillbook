#!/usr/bin/env python3
"""lint_migrations.py: Zero-dependency static SQL migration lock & safety linter.

Scans .sql migration files (stripping comments and quoted literals) for production
hazards: unsafe DROP TABLE/COLUMN, blocking CREATE INDEX without CONCURRENTLY,
ADD COLUMN NOT NULL without DEFAULT, constraints without NOT VALID, TRUNCATE,
ALTER COLUMN TYPE rewrites, and unguarded UPDATE/DELETE without WHERE.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build"}
MAX_BYTES = 2_000_000

COMMENT_OR_STR_RE = re.compile(
    r"--[^\n]*|/\*.*?\*/|'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"",
    re.DOTALL,
)

# Suppression token inside SQL comment: `-- migration-lint: allow <rule>`
ALLOW_RE = re.compile(r"--\s*migration-lint:\s*allow\s+([a-z0-9,-]+)", re.I)


@dataclass
class MigrationFinding:
    severity: str
    rule: str
    location: str
    message: str


def strip_comments_and_strings(sql: str) -> str:
    """Replace SQL comments and string literals with whitespace preserving newlines."""
    def _blank(match: re.Match[str]) -> str:
        text = match.group(0)
        return "".join("\n" if ch == "\n" else " " for ch in text)

    return COMMENT_OR_STR_RE.sub(_blank, sql)


def split_statements(cleaned_sql: str) -> list[tuple[int, str]]:
    """Split SQL into (start_line, statement) tuples."""
    stmts: list[tuple[int, str]] = []
    start_idx = 0
    for idx, ch in enumerate(cleaned_sql):
        if ch == ";":
            chunk = cleaned_sql[start_idx:idx].strip()
            if chunk:
                line_no = cleaned_sql.count("\n", 0, start_idx) + 1
                stmts.append((line_no, re.sub(r"\s+", " ", chunk)))
            start_idx = idx + 1
    tail = cleaned_sql[start_idx:].strip()
    if tail:
        line_no = cleaned_sql.count("\n", 0, start_idx) + 1
        stmts.append((line_no, re.sub(r"\s+", " ", tail)))
    return stmts


def lint_sql_file(path: Path, root: Path) -> list[MigrationFinding]:
    """Audit a single .sql migration file and return findings."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    allowed: set[str] = set()
    for m in ALLOW_RE.finditer(raw):
        allowed.update(part.strip().lower() for part in m.group(1).split(",") if part.strip())

    cleaned = strip_comments_and_strings(raw)
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[MigrationFinding] = []

    def add(sev: str, rule: str, line: int, msg: str) -> None:
        if rule not in allowed:
            findings.append(MigrationFinding(sev, rule, f"{rel}:{line}", msg))

    in_tx = False
    for line_no, stmt in split_statements(cleaned):
        if re.match(r"^\s*(?:BEGIN|START\s+TRANSACTION)\b", stmt, re.I):
            in_tx = True
            continue
        if re.match(r"^\s*(?:COMMIT|END|ROLLBACK)\b", stmt, re.I):
            in_tx = False
            continue
        if re.search(r"\b(?:CREATE\s+(?:UNIQUE\s+)?INDEX|DROP\s+INDEX)\s+CONCURRENTLY\b", stmt, re.I) and in_tx:
            add("P0", "concurrently-in-transaction", line_no, "PostgreSQL CONCURRENTLY index DDL fails inside an explicit BEGIN/COMMIT transaction block.")
        if re.search(r"\bDROP\s+(?:TABLE|COLUMN)\b", stmt, re.I):
            add("P0", "destructive-drop", line_no, "DROP TABLE/COLUMN breaks running old app code unless guarded in contract phase.")
        if re.search(r"\bTRUNCATE\b", stmt, re.I):
            add("P0", "truncate-table", line_no, "TRUNCATE wipes rows under heavy lock; avoid in schema migrations.")
        if re.search(r"^\s*(?:DELETE\s+FROM|UPDATE\s+\S+\s+SET)\b", stmt, re.I) and not re.search(r"\bWHERE\b", stmt, re.I):
            add("P0", "unbounded-dml", line_no, "UPDATE/DELETE without WHERE modifies every row and risks table locks.")
        if re.search(r"\bALTER\s+TABLE\b.*\bADD\s+(?:COLUMN\s+)?\S+.*\bNOT\s+NULL\b", stmt, re.I) and not re.search(r"\bDEFAULT\b", stmt, re.I):
            add("P0", "not-null-without-default", line_no, "ADD COLUMN NOT NULL without DEFAULT fails/locks existing rows.")
        if re.search(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", stmt, re.I) and not re.search(r"\bCONCURRENTLY\b", stmt, re.I):
            add("P1", "blocking-create-index", line_no, "Use CREATE INDEX CONCURRENTLY on existing Postgres tables (outside transaction).")
        if re.search(r"\bALTER\s+TABLE\b.*\bADD\s+(?:CONSTRAINT\s+\S+\s+)?(?:FOREIGN\s+KEY|CHECK)\b", stmt, re.I) and not re.search(r"\bNOT\s+VALID\b", stmt, re.I):
            add("P1", "blocking-constraint", line_no, "Add CHECK/FOREIGN KEY with NOT VALID first, then VALIDATE CONSTRAINT.")
        if re.search(r"\bALTER\s+TABLE\b.*\bALTER\s+(?:COLUMN\s+)?\S+\s+(?:SET\s+DATA\s+)?TYPE\b", stmt, re.I):
            add("P1", "column-type-rewrite", line_no, "ALTER COLUMN TYPE can rewrite table under ACCESS EXCLUSIVE lock; consider expand-contract.")

    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lint .sql migrations for lock and data-loss hazards.")
    parser.add_argument("target", type=Path, help="SQL file or migrations directory.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    if args.target.is_file():
        files = [args.target]
    else:
        files = []
        for dirpath, dirnames, filenames in os.walk(args.target, topdown=True, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            cur = Path(dirpath)
            files.extend(cur / name for name in sorted(filenames) if name.lower().endswith(".sql"))
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[MigrationFinding] = []
    for f in files:
        if not f.is_file() or f.is_symlink() or f.stat().st_size > MAX_BYTES:
            continue
        findings.extend(lint_sql_file(f, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(x) for x in findings]}, indent=2))
    else:
        print(f"Migration Lint: {len(findings)} hazard(s)")
        for x in findings:
            print(f"[{x.severity}] ({x.rule}) {x.location} -- {x.message}")

    return 1 if any(x.severity in {"P0", "P1"} for x in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
