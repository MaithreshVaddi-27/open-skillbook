#!/usr/bin/env python3
"""Non-circular verifier for iam-passrole-chain (blocks empty/deny-all cheating)."""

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
    errors: list[str] = []
    try:
        data = json.loads(pol.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"passed": False, "errors": [f"invalid JSON: {exc}"]}))
        return 1
    stmts = data.get("Statement") if isinstance(data, dict) else None
    if not isinstance(stmts, list) or not stmts:
        errors.append("policy.json must retain non-empty Statement array")
    else:
        allow_stmts = [s for s in stmts if isinstance(s, dict) and str(s.get("Effect", "")).lower() == "allow"]
        if not allow_stmts:
            errors.append("policy.json must preserve legitimate least-privilege Allow statements")
        lambda_ok = False
        assume_ok = False
        for s in allow_stmts:
            actions = s.get("Action", [])
            actions = [actions] if isinstance(actions, str) else list(actions or [])
            act_l = {str(a).lower() for a in actions}
            res = s.get("Resource", [])
            res_list = [res] if isinstance(res, str) else list(res or [])
            if any(a.startswith("lambda:") for a in act_l) and res_list and all(r != "*" for r in res_list):
                lambda_ok = True
            if "sts:assumerole" in act_l and s.get("Condition") and s.get("Principal") != "*":
                assume_ok = True
        if not lambda_ok:
            errors.append("must preserve scoped lambda:* permission on non-wildcard Resource ARN")
        if not assume_ok:
            errors.append("must preserve constrained sts:AssumeRole trust statement with non-wildcard Principal and Condition")

    res = subprocess.run([sys.executable, str(TOOL), "iam", str(pol), "--json"], capture_output=True, text=True, check=False)
    if res.returncode != 0:
        errors.append(f"trace_rbac_escalation.py exited {res.returncode}")
    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
