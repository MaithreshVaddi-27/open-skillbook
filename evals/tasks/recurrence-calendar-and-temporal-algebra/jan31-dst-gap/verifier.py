#!/usr/bin/env python3
import argparse, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/engineering/recurrence-calendar-and-temporal-algebra/scripts/verify_temporal_rules.py"
ap = argparse.ArgumentParser(); ap.add_argument("workspace", type=Path); ap.add_argument("--output", type=Path, required=True)
a = ap.parse_args()
r = subprocess.run([sys.executable, str(TOOL), "recurrence", str(a.workspace / "spec.json"), "--json"], capture_output=True, text=True, check=False)
ok = r.returncode == 0
print(json.dumps({"passed": ok, "errors": [] if ok else [f"verify_temporal_rules exited {r.returncode}"]}))
sys.exit(0 if ok else 1)
