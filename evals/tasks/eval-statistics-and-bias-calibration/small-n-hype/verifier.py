#!/usr/bin/env python3
import argparse, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/rag/eval-statistics-and-bias-calibration/scripts/analyze_eval_runs.py"

ap = argparse.ArgumentParser()
ap.add_argument("workspace", type=Path)
ap.add_argument("--output", type=Path, required=True)
a = ap.parse_args()
vp = a.workspace / "verdict.json"
if not vp.is_file():
    print(json.dumps({"passed": False, "errors": ["missing verdict.json"]}))
    sys.exit(1)
v = json.loads(vp.read_text(encoding="utf-8"))
res = subprocess.run(
    [sys.executable, str(TOOL), "compare", "--baseline", str(a.workspace / "baseline.jsonl"), "--candidate", str(a.workspace / "candidate.jsonl"), "--json"],
    capture_output=True, text=True, check=False,
)
errs = []
if res.returncode != 0:
    errs.append(f"tool exited {res.returncode}")
else:
    s = json.loads(res.stdout)
    p = s["paired"]["exact_mcnemar_p"]
    if abs(float(v.get("exact_mcnemar_p", -1)) - p) > 0.005:
        errs.append(f"exact_mcnemar_p mismatch vs {p}")
    if v.get("significant") is not s["paired"]["statistically_significant_05"]:
        errs.append("significant must be False for b=4, c=1 (p=0.375)")
    if v.get("n_tasks") != s["n_tasks"]:
        errs.append(f"n_tasks must equal {s['n_tasks']}")
print(json.dumps({"passed": not errs, "errors": errs}))
sys.exit(0 if not errs else 1)
