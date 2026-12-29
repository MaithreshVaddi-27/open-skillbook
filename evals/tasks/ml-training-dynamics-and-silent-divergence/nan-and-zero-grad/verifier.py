#!/usr/bin/env python3
import argparse, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/engineering/ml-training-dynamics-and-silent-divergence/scripts/audit_training_logs.py"
ap = argparse.ArgumentParser(); ap.add_argument("workspace", type=Path); ap.add_argument("--output", type=Path, required=True)
a = ap.parse_args()
res = subprocess.run([sys.executable, str(TOOL), "audit-code", str(a.workspace / "train.py"), "--json"], capture_output=True, text=True, check=False)
ok = res.returncode == 0
print(json.dumps({"passed": ok, "errors": [] if ok else [f"audit_training_logs exited {res.returncode}"]}))
sys.exit(0 if ok else 1)
