#!/usr/bin/env python3
import argparse, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/engineering/scientific-solver-verification-and-uq/scripts/verify_convergence.py"
ap = argparse.ArgumentParser(); ap.add_argument("workspace", type=Path); ap.add_argument("--output", type=Path, required=True)
a = ap.parse_args()
errs = []
for sub, fn in (("stability", "params.json"), ("dimensions", "eq.json")):
    r = subprocess.run([sys.executable, str(TOOL), sub, str(a.workspace / fn), "--json"], capture_output=True, text=True, check=False)
    if r.returncode != 0: errs.append(f"{sub} failed (exit {r.returncode})")
print(json.dumps({"passed": not errs, "errors": errs}))
sys.exit(0 if not errs else 1)
