#!/usr/bin/env python3
"""Deterministic verifier for iam-passrole-chain task."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/security/k8s-rbac-graph-and-cloud-blast-radius/scripts/trace_rbac_escalation.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    pol = args.workspace / "policy.json"
    if not pol.is_file():
        print(json.dumps({"passed": False, "errors": ["missing policy.json"]}))
        return 1
    res = subprocess.run([sys.executable, str(TOOL), "iam", str(pol), "--json"], capture_output=True, text=True, check=False)
    passed = res.returncode == 0
    errors = [] if passed else [f"trace_rbac_escalation.py exited {res.returncode}"]
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
