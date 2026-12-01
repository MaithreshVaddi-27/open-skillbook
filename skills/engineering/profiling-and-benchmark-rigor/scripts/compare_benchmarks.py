#!/usr/bin/env python3
"""compare_benchmarks.py: Zero-dependency statistical comparison of baseline vs candidate
benchmark latency/duration samples (lower is better).

Reads two JSON files containing numeric sample arrays (`[12.1, 11.9, ...]`) or
`{"samples": [...]}` objects and reports `min`, `p50` (median), `p95`, `p99`, `iqr`,
and `cv_pct`, flagging:
- P0: Regression (candidate median slower than baseline beyond tolerance)
- P1: Too few samples (< 10) for reliable tail percentiles or high noise (`cv_pct > 15%`)
- P1: Negligible / noisy delta (< min_improvement_pct, default 5%)
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class BenchFinding:
    severity: str
    rule: str
    location: str
    message: str


def _load_samples(path: Path) -> list[float]:
    raw = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    seq = raw["samples"] if isinstance(raw, dict) and "samples" in raw else raw
    if not isinstance(seq, list) or not seq:
        raise ValueError(f"{path.name}: expected non-empty numeric list or {{'samples': [...]}}.")
    out: list[float] = []
    for item in seq:
        val = float(item)
        if not math.isfinite(val) or val < 0:
            raise ValueError(f"{path.name}: sample values must be finite and >= 0 (got {item}).")
        out.append(val)
    return out


def _percentile(sorted_vals: list[float], p: float) -> float:
    idx = (len(sorted_vals) - 1) * (p / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (idx - lo)


def summarize(samples: list[float]) -> dict[str, float]:
    s = sorted(samples)
    mean = statistics.fmean(s)
    stdev = statistics.stdev(s) if len(s) >= 2 else 0.0
    q1 = _percentile(s, 25.0)
    q3 = _percentile(s, 75.0)
    cv = (stdev / mean * 100.0) if mean > 0 else 0.0
    return {
        "n": float(len(s)),
        "min": round(s[0], 4),
        "p50": round(_percentile(s, 50.0), 4),
        "p95": round(_percentile(s, 95.0), 4),
        "p99": round(_percentile(s, 99.0), 4),
        "iqr": round(q3 - q1, 4),
        "cv_pct": round(cv, 2),
    }


def compare(
    base: list[float],
    cand: list[float],
    max_cv: float = 15.0,
    min_improvement_pct: float = 5.0,
) -> tuple[dict[str, Any], list[BenchFinding]]:
    """Compute statistical summary and detect regressions or noisy/underpowered runs."""
    findings: list[BenchFinding] = []
    bs = summarize(base)
    cs = summarize(cand)

    if len(base) < 10 or len(cand) < 10:
        findings.append(
            BenchFinding(
                "P1",
                "underpowered-sample-count",
                "samples",
                f"Need >= 10 post-warmup samples per arm for tail stats (baseline={len(base)}, candidate={len(cand)}).",
            )
        )
    if bs["cv_pct"] > max_cv or cs["cv_pct"] > max_cv:
        findings.append(
            BenchFinding(
                "P1",
                "high-benchmark-variance",
                "variance",
                f"High noise CV% (baseline={bs['cv_pct']}%, candidate={cs['cv_pct']}% > {max_cv}%); stabilize CPU/warmups.",
            )
        )

    speedup = (bs["p50"] / cs["p50"]) if cs["p50"] > 0 else 1.0
    pct_change = ((bs["p50"] - cs["p50"]) / bs["p50"] * 100.0) if bs["p50"] > 0 else 0.0

    if pct_change < -2.0:
        findings.append(
            BenchFinding(
                "P0",
                "candidate-median-regression",
                "p50",
                f"Candidate median p50 ({cs['p50']}) is slower than baseline ({bs['p50']}).",
            )
        )
    elif pct_change < min_improvement_pct:
        findings.append(
            BenchFinding(
                "P1",
                "negligible-speedup-claim",
                "p50",
                f"Median improvement {pct_change:.2f}% is below {min_improvement_pct:.1f}% noise floor; avoid added complexity.",
            )
        )

    summary = {
        "baseline": bs,
        "candidate": cs,
        "median_speedup_x": round(speedup, 3),
        "median_improvement_pct": round(pct_change, 2),
    }
    return summary, findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Statistically compare baseline vs candidate latency samples.")
    parser.add_argument("baseline", type=Path, help="Baseline samples JSON file.")
    parser.add_argument("candidate", type=Path, help="Candidate samples JSON file.")
    parser.add_argument("--max-cv", type=float, default=15.0)
    parser.add_argument("--min-improvement", type=float, default=5.0)
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.baseline.is_file() or not args.candidate.is_file():
        print("ERROR: Both baseline and candidate JSON files must exist.", file=sys.stderr)
        return 2

    try:
        base = _load_samples(args.baseline)
        cand = _load_samples(args.candidate)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Invalid benchmark sample file: {exc}", file=sys.stderr)
        return 2

    summary, findings = compare(base, cand, max_cv=args.max_cv, min_improvement_pct=args.min_improvement)
    if args.json:
        print(json.dumps({"summary": summary, "count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Benchmark Comparison: speedup={summary['median_speedup_x']}x ({summary['median_improvement_pct']}%)")
        print(f"Summary: {summary}")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
