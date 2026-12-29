#!/usr/bin/env python3
"""Deterministic verifier for diff-ssrf-lockfile task."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
AUDITOR = ROOT / "skills/security/differential-security-and-supply-chain-forensics/scripts/audit_diff_and_supply_chain.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    before = args.workspace / "before"
    after = args.workspace / "after"
    if not before.is_dir() or not after.is_dir():
        print(json.dumps({"passed": False, "errors": ["missing before/ or after/ directory"]}))
        return 1

    res = subprocess.run(
        [sys.executable, str(AUDITOR), "--before-dir", str(before), "--after-dir", str(after), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    errors: list[str] = []
    if res.returncode != 0:
        errors.append(f"audit_diff_and_supply_chain.py exited {res.returncode} (P0/P1 regressions remain)")
    helpers_text = (after / "helpers.py").read_text(encoding="utf-8") if (after / "helpers.py").is_file() else ""
    if "is_private" not in helpers_text:
        errors.append("after/helpers.py is missing is_private SSRF guard")

    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
