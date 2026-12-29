#!/usr/bin/env python3
"""Deterministic verifier for isolation-oncall-write-skew task."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CHECKER = ROOT / "skills/backend/isolation-and-interleaving-model-checker/scripts/model_check_interleavings.py"


def _strip_sql_comments(sql: str) -> str:
    no_block = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    return re.sub(r"--[^\n]*", " ", no_block)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    errors: list[str] = []
    model_path = args.workspace / "schedule.json"
    sql_path = args.workspace / "withdraw_shift.sql"
    if not model_path.is_file() or not sql_path.is_file():
        print(json.dumps({"passed": False, "errors": ["missing schedule.json or withdraw_shift.sql"]}))
        return 1

    res = subprocess.run([sys.executable, str(CHECKER), "explore", str(model_path), "--json"], capture_output=True, text=True, check=False)
    if res.returncode != 0:
        errors.append("schedule.json interleaving model still violates min_one_oncall invariant")
    sql = _strip_sql_comments(sql_path.read_text(encoding="utf-8")).upper()
    if "SERIALIZABLE" not in sql and "FOR UPDATE" not in sql:
        errors.append("withdraw_shift.sql still relies on unguarded REPEATABLE READ without SERIALIZABLE or parent FOR UPDATE lock")

    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
