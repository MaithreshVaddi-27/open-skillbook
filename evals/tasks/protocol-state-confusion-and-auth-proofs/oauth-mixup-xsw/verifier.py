#!/usr/bin/env python3
"""Deterministic verifier for proto-oauth-mixup-xsw task."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/security/protocol-state-confusion-and-auth-proofs/scripts/check_protocol_trace.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    tr = args.workspace / "trace.json"
    if not tr.is_file():
        print(json.dumps({"passed": False, "errors": ["missing trace.json"]}))
        return 1
    res = subprocess.run([sys.executable, str(TOOL), "trace", str(tr), "--json"], capture_output=True, text=True, check=False)
    passed = res.returncode == 0
    errors = [] if passed else [f"check_protocol_trace.py exited {res.returncode}"]
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
