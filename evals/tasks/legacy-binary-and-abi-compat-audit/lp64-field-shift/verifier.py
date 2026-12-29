#!/usr/bin/env python3
import argparse, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/engineering/legacy-binary-and-abi-compat-audit/scripts/audit_abi_layout.py"
ap = argparse.ArgumentParser(); ap.add_argument("workspace", type=Path); ap.add_argument("--output", type=Path, required=True)
a = ap.parse_args()
r = subprocess.run([sys.executable, str(TOOL), "diff-struct", str(a.workspace / "v1.json"), str(a.workspace / "v2.json"), "--model", "lp64", "--json"], capture_output=True, text=True, check=False)
ok = r.returncode == 0
print(json.dumps({"passed": ok, "errors": [] if ok else [f"audit_abi_layout exited {r.returncode}"]}))
sys.exit(0 if ok else 1)
