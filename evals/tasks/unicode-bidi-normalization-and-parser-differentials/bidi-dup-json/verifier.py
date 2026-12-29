#!/usr/bin/env python3
import argparse, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/security/unicode-bidi-normalization-and-parser-differentials/scripts/audit_unicode_and_json_diffs.py"
ap = argparse.ArgumentParser(); ap.add_argument("workspace", type=Path); ap.add_argument("--output", type=Path, required=True)
a = ap.parse_args()
r = subprocess.run([sys.executable, str(TOOL), "scan", str(a.workspace), "--json"], capture_output=True, text=True, check=False)
ok = r.returncode == 0
print(json.dumps({"passed": ok, "errors": [] if ok else [f"unicode audit exited {r.returncode}"]}))
sys.exit(0 if ok else 1)
