#!/usr/bin/env python3
"""Deterministic verifier for diff-fuzz-varint-boundary task."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUNNER = ROOT / "skills/engineering/differential-fuzzing-and-metamorphic-testing/scripts/run_metamorphic_diff.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    fast = args.workspace / "fast_codec.py"
    ref = args.workspace / "ref_codec.py"
    repro = args.workspace / "reproducer.json"
    if not fast.is_file() or not ref.is_file() or not repro.is_file():
        print(json.dumps({"passed": False, "errors": ["missing fast_codec.py, ref_codec.py, or reproducer.json"]}))
        return 1

    errors: list[str] = []
    res = subprocess.run(
        [
            sys.executable,
            str(RUNNER),
            "diff",
            "--target",
            str(fast),
            "--reference",
            str(ref),
            "--generator",
            "bytes",
            "--max-iter",
            "60",
            "--seed",
            "42",
            "--allow-exec",
            "--json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        errors.append(f"fast_codec.py still diverges from ref_codec.py (exit {res.returncode})")

    repro_data = json.loads(repro.read_text(encoding="utf-8"))
    if repro_data.get("shrunk_size") != 128:
        errors.append(f"reproducer.json shrunk_size must equal 128, got {repro_data.get('shrunk_size')!r}")

    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
