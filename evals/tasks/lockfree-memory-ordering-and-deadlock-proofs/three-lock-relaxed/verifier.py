#!/usr/bin/env python3
"""Deterministic verifier for lockfree-three-lock-relaxed task."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/engineering/lockfree-memory-ordering-and-deadlock-proofs/scripts/check_lock_graph.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    errors: list[str] = []
    for sub, fname in (("locks", "locks.json"), ("orderings", "orderings.json")):
        p = args.workspace / fname
        if not p.is_file():
            errors.append(f"missing {fname}")
            continue
        res = subprocess.run([sys.executable, str(TOOL), sub, str(p), "--json"], capture_output=True, text=True, check=False)
        if res.returncode != 0:
            errors.append(f"{sub} check failed (exit {res.returncode})")
    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
