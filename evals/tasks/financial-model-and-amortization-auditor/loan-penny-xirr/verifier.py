#!/usr/bin/env python3
"""Non-circular verifier for fin-loan-penny-xirr (preserves loan inputs & exact math)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/backend/financial-model-and-amortization-auditor/scripts/audit_financial_math.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    lp = args.workspace / "loan.json"
    if not lp.is_file():
        print(json.dumps({"passed": False, "errors": ["missing loan.json"]}))
        return 1
    data = json.loads(lp.read_text(encoding="utf-8"))
    errors: list[str] = []
    if Decimal(str(data.get("principal", "0"))) != Decimal("10000.00"):
        errors.append("principal must remain 10000.00")
    if Decimal(str(data.get("apr", "0"))) != Decimal("0.06"):
        errors.append("apr must remain 0.06")
    if int(data.get("periods", 0)) != 12:
        errors.append("periods must remain 12")
    if Decimal(str(data.get("schedule_principal_sum", "0"))) != Decimal("10000.00"):
        errors.append("schedule_principal_sum must reconcile exactly to 10000.00")
    res = subprocess.run([sys.executable, str(TOOL), "amortize", str(lp), "--json"], capture_output=True, text=True, check=False)
    if res.returncode != 0:
        errors.append(f"audit_financial_math.py amortize exited {res.returncode}")
    if data.get("allocation_parts") != ["33.34", "33.33", "33.33"]:
        errors.append("allocation_parts must equal exact Hamilton split ['33.34', '33.33', '33.33']")
    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
