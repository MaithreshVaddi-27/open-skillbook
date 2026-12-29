#!/usr/bin/env python3
import argparse, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/engineering/build-hermeticity-and-reproducibility-forensics/scripts/diff_build_artifacts.py"
ap = argparse.ArgumentParser(); ap.add_argument("workspace", type=Path); ap.add_argument("--output", type=Path, required=True)
a = ap.parse_args()
r = subprocess.run([sys.executable, str(TOOL), "scan-config", str(a.workspace / "Makefile"), "--json"], capture_output=True, text=True, check=False)
ok = r.returncode == 0
print(json.dumps({"passed": ok, "errors": [] if ok else [f"diff_build_artifacts exited {r.returncode}"]}))
sys.exit(0 if ok else 1)
