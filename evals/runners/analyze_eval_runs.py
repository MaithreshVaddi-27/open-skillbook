#!/usr/bin/env python3
"""analyze_eval_runs.py: Pure-stdlib statistical evaluation, judge calibration & leakage engine.

Subcommands:
  compare  --baseline base.jsonl --candidate cand.jsonl [--k 3] [--bootstrap 2000] [--seed 42] [--require-sig] [--json]
  judge    --ratings ratings.jsonl [--swaps swaps.jsonl] [--min-kappa 0.70] [--min-swap 0.90] [--max-len-r 0.20] [--json]
  leakage  --train fewshot.jsonl --eval eval.jsonl [--ngram 5] [--max-jaccard 0.50] [--json]

Exit codes:
  0 = gates passed (or informative compare without --require-sig)
  1 = gate failed (insufficient significance with --require-sig, uncalibrated judge, or leakage detected)
  2 = usage / input schema error

Input formats (JSONL):
  compare: {"id": "task-01", "passed": true}  OR  {"id": "task-01", "trials": [true, false, true]}
  judge ratings: {"id": "x", "human": 1, "judge": 1, "len_a": 120}  (nominal or ordinal numeric)
  judge swaps:   {"id": "x", "ab": "A", "ba": "B", "len_a": 120, "len_b": 300}
                 (consistent when ab != ba if both name position, i.e., same underlying item won)
  leakage:       {"id": "x", "text": "..."}  (falls back to "query" or "prompt")
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

WORD_RE = re.compile(r"[a-z0-9]+")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        obj = json.loads(line)
        if not isinstance(obj, dict):
            raise ValueError(f"{path.name}:{lineno} must be a JSON object")
        rows.append(obj)
    return rows


def wilson_ci(successes: int, count: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """95% Wilson score confidence interval bounded inside [0.0, 1.0]."""
    if count <= 0:
        return (0.0, 0.0)
    p = successes / count
    z2 = z * z
    denom = 1.0 + z2 / count
    center = (p + z2 / (2.0 * count)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) / count) + (z2 / (4.0 * count * count)))
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def exact_mcnemar_p(b: int, c: int) -> float:
    """Exact two-sided binomial McNemar p-value for discordant pairs (b, c)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return round(min(1.0, 2.0 * tail), 6)


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased estimator 1 - C(n - c, k) / C(n, k) from Chen et al. (2021)."""
    if k <= 0 or n <= 0 or c < 0 or c > n:
        return 0.0
    k_eff = min(k, n)
    if n - c < k_eff:
        return 1.0
    return 1.0 - (math.comb(n - c, k_eff) / math.comb(n, k_eff))


def required_paired_n(delta: float, discordant_rate: float = 0.25, alpha: float = 0.05, power: float = 0.80) -> int | None:
    """Approximate paired sample size for McNemar test at two-sided alpha and power."""
    if abs(delta) < 1e-6 or discordant_rate <= 0:
        return None
    z_alpha = 1.959963984540054 if abs(alpha - 0.05) < 1e-4 else 2.5758293035489004
    z_beta = 0.8416212335729143 if abs(power - 0.80) < 1e-4 else 1.2815515655446004
    num = (z_alpha * math.sqrt(discordant_rate) + z_beta * math.sqrt(max(1e-9, discordant_rate - delta * delta))) ** 2
    return max(1, math.ceil(num / (delta * delta)))


def _index_runs(rows: list[dict[str, Any]], label: str) -> dict[str, list[bool]]:
    indexed: dict[str, list[bool]] = {}
    for row_num, row in enumerate(rows, start=1):
        cid = row.get("id")
        if not isinstance(cid, str) or not cid.strip():
            raise ValueError(f"{label} row {row_num}: missing string `id`")
        if cid in indexed:
            raise ValueError(f"{label} row {row_num}: duplicate `id` {cid!r}")
        if "trials" in row:
            trials = row["trials"]
            if not isinstance(trials, list) or not trials or any(not isinstance(x, bool) for x in trials):
                raise ValueError(f"{label} row {row_num}: `trials` must be a non-empty list of booleans")
            indexed[cid] = list(trials)
        elif isinstance(row.get("passed"), bool):
            indexed[cid] = [row["passed"]]
        else:
            raise ValueError(f"{label} row {row_num}: provide boolean `passed` or boolean list `trials`")
    return indexed


def compare_runs(
    base_rows: list[dict[str, Any]],
    cand_rows: list[dict[str, Any]],
    k: int = 3,
    n_bootstrap: int = 2000,
    seed: int = 42,
) -> dict[str, Any]:
    """Compare paired baseline vs candidate runs at the task (cluster) level."""
    base_map = _index_runs(base_rows, "baseline")
    cand_map = _index_runs(cand_rows, "candidate")
    if base_map.keys() != cand_map.keys():
        raise ValueError(
            f"Task IDs must match; baseline-only={sorted(base_map.keys() - cand_map.keys())}, "
            f"candidate-only={sorted(cand_map.keys() - base_map.keys())}"
        )
    task_ids = sorted(base_map)
    if not task_ids:
        raise ValueError("No paired tasks supplied")

    n = len(task_ids)
    # Per-task mean pass rate + majority outcome (ties count as False so no order bias)
    base_rates = [sum(base_map[t]) / len(base_map[t]) for t in task_ids]
    cand_rates = [sum(cand_map[t]) / len(cand_map[t]) for t in task_ids]
    base_maj = [sum(base_map[t]) > len(base_map[t]) / 2 for t in task_ids]
    cand_maj = [sum(cand_map[t]) > len(cand_map[t]) / 2 for t in task_ids]

    base_ok = sum(base_maj)
    cand_ok = sum(cand_maj)
    b = sum(1 for bm, cm in zip(base_maj, cand_maj) if not bm and cm)
    c = sum(1 for bm, cm in zip(base_maj, cand_maj) if bm and not cm)
    p_mcnemar = exact_mcnemar_p(b, c)

    diffs = [cr - br for br, cr in zip(base_rates, cand_rates)]
    mean_delta = sum(diffs) / n

    # Deterministic task-level (cluster) bootstrap 95% CI
    rng = random.Random(seed)
    boot_means: list[float] = []
    for _ in range(n_bootstrap):
        sample = [diffs[rng.randrange(n)] for _ in range(n)]
        boot_means.append(sum(sample) / n)
    boot_means.sort()
    lo_idx = int(0.025 * len(boot_means))
    hi_idx = min(len(boot_means) - 1, int(0.975 * len(boot_means)))

    # Reliability metrics (pass@k and empirical pass^k)
    def reliability(run_map: dict[str, list[bool]]) -> dict[str, Any]:
        counts = [(len(run_map[t]), sum(run_map[t])) for t in task_ids]
        min_trials = min(nt for nt, _ in counts)
        k_eff = min(k, min_trials)
        patk = sum(pass_at_k(nt, nc, k_eff) for nt, nc in counts) / n
        all_k = sum(1 for nt, nc in counts if nc == nt and nt >= k_eff) / n if k_eff > 1 else sum(nc / nt for nt, nc in counts) / n
        return {
            "k_effective": k_eff,
            "min_trials_per_task": min_trials,
            "pass_at_k": round(patk, 4),
            "pass_pow_k_empirical": round(all_k, 4),
            "mean_task_rate": round(sum(nc / nt for nt, nc in counts) / n, 4),
        }

    all_pass = [t for t in task_ids if all(base_map[t]) and all(cand_map[t])]
    all_fail = [t for t in task_ids if not any(base_map[t]) and not any(cand_map[t])]
    improved = [t for t, bm, cm in zip(task_ids, base_maj, cand_maj) if not bm and cm]
    regressed = [t for t, bm, cm in zip(task_ids, base_maj, cand_maj) if bm and not cm]
    disc_rate = (b + c) / n if n else 0.0

    ci_lo = round(boot_means[lo_idx], 4)
    ci_hi = round(boot_means[hi_idx], 4)
    significant = bool(p_mcnemar < 0.05 and (ci_lo > 0.0 or ci_hi < 0.0))

    return {
        "n_tasks": n,
        "baseline": {
            "majority_pass": base_ok,
            "majority_rate": round(base_ok / n, 4),
            "wilson_95_ci": list(wilson_ci(base_ok, n)),
            **reliability(base_map),
        },
        "candidate": {
            "majority_pass": cand_ok,
            "majority_rate": round(cand_ok / n, 4),
            "wilson_95_ci": list(wilson_ci(cand_ok, n)),
            **reliability(cand_map),
        },
        "paired": {
            "improved_b": b,
            "regressed_c": c,
            "exact_mcnemar_p": p_mcnemar,
            "mean_rate_delta": round(mean_delta, 4),
            "bootstrap_95_ci": [ci_lo, ci_hi],
            "bootstrap_resamples": n_bootstrap,
            "bootstrap_seed": seed,
            "statistically_significant_05": significant,
            "approx_n_for_10pp_80pct_power": required_paired_n(0.10, max(disc_rate, 0.20)),
            "improved_ids": improved,
            "regressed_ids": regressed,
        },
        "saturation": {
            "all_pass_count": len(all_pass),
            "all_fail_count": len(all_fail),
            "saturated_ratio": round((len(all_pass) + len(all_fail)) / n, 4),
            "all_pass_ids": all_pass,
            "all_fail_ids": all_fail,
        },
        "claim_status": "SIGNIFICANT_IMPROVEMENT" if (significant and mean_delta > 0) else (
            "SIGNIFICANT_REGRESSION" if (significant and mean_delta < 0) else "DIRECTIONAL_OR_INCONCLUSIVE"
        ),
    }


def _cohens_kappa(xs: list[Any], ys: list[Any]) -> tuple[float, float, float]:
    """Return (raw_agreement, cohens_kappa, pabak) for paired nominal labels."""
    n = len(xs)
    if n == 0:
        return (0.0, 0.0, 0.0)
    po = sum(1 for a, b in zip(xs, ys) if a == b) / n
    cx, cy = Counter(xs), Counter(ys)
    cats = set(cx) | set(cy)
    pe = sum((cx[k] / n) * (cy[k] / n) for k in cats)
    kappa = 1.0 if abs(1.0 - pe) < 1e-12 else (po - pe) / (1.0 - pe)
    pabak = 2.0 * po - 1.0
    return (round(po, 4), round(kappa, 4), round(pabak, 4))


def _quadratic_weighted_kappa(xs: list[float], ys: list[float]) -> float | None:
    cats = sorted(set(xs) | set(ys))
    m = len(cats)
    if m < 2 or not xs:
        return None
    idx = {c: i for i, c in enumerate(cats)}
    n = len(xs)
    obs = [[0.0] * m for _ in range(m)]
    cx = [0.0] * m
    cy = [0.0] * m
    for a, b in zip(xs, ys):
        ia, ib = idx[a], idx[b]
        obs[ia][ib] += 1.0
        cx[ia] += 1.0
        cy[ib] += 1.0
    num = 0.0
    den = 0.0
    denom_sq = float((m - 1) ** 2)
    for i in range(m):
        for j in range(m):
            w = ((i - j) ** 2) / denom_sq
            num += w * obs[i][j]
            den += w * (cx[i] * cy[j] / n)
    return 1.0 if den == 0.0 else round(1.0 - (num / den), 4)


def _krippendorff_alpha_interval(xs: list[float], ys: list[float]) -> float | None:
    """Two-coder Krippendorff's alpha (interval metric) over paired numeric ratings."""
    n = len(xs)
    if n < 2:
        return None
    do = sum((a - b) ** 2 for a, b in zip(xs, ys)) / n
    all_vals = list(xs) + list(ys)
    mean_v = statistics.fmean(all_vals)
    # Expected disagreement E[(X - Y)^2] over all 2n*(2n-1) distinct pairs
    var_sum = sum((v - mean_v) ** 2 for v in all_vals)
    de = (2.0 * var_sum) / (len(all_vals) - 1)
    if de == 0.0:
        return 1.0
    return round(1.0 - (do / de), 4)


def _pearson_r(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    dx = math.sqrt(sum((a - mx) ** 2 for a in xs))
    dy = math.sqrt(sum((b - my) ** 2 for b in ys))
    if dx == 0.0 or dy == 0.0:
        return None
    return round(num / (dx * dy), 4)


def evaluate_judge(
    rating_rows: list[dict[str, Any]],
    swap_rows: list[dict[str, Any]] | None = None,
    min_kappa: float = 0.70,
    min_swap: float = 0.90,
    max_len_r: float = 0.20,
) -> dict[str, Any]:
    xs = [r["human"] for r in rating_rows]
    ys = [r["judge"] for r in rating_rows]
    raw_agree, kappa, pabak = _cohens_kappa(xs, ys)
    numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in xs + ys)
    qwk = _quadratic_weighted_kappa([float(v) for v in xs], [float(v) for v in ys]) if numeric else None
    alpha = _krippendorff_alpha_interval([float(v) for v in xs], [float(v) for v in ys]) if numeric else None

    findings: list[str] = []
    if len(rating_rows) < 30:
        findings.append(f"small-calibration-sample: n={len(rating_rows)} (<30 recommended)")
    if kappa < min_kappa and (qwk is None or qwk < min_kappa):
        findings.append(f"low-inter-rater-agreement: kappa={kappa}, qwk={qwk} (<{min_kappa})")

    swap_stats: dict[str, Any] | None = None
    if swap_rows:
        consistent = 0
        win_first = 0
        valid_swaps = 0
        len_diffs: list[float] = []
        longer_won: list[float] = []
        for s in swap_rows:
            ab = s.get("ab")
            ba = s.get("ba")
            if ab not in {"A", "B", "tie"} or ba not in {"A", "B", "tie"}:
                continue
            valid_swaps += 1
            if (ab == "tie" and ba == "tie") or (ab in {"A", "B"} and ba in {"A", "B"} and ab != ba):
                consistent += 1
            if ab == "A":
                win_first += 1
            if ba == "A":
                win_first += 1
            if isinstance(s.get("len_a"), (int, float)) and isinstance(s.get("len_b"), (int, float)) and ab in {"A", "B"}:
                len_diffs.append(float(s["len_a"]) - float(s["len_b"]))
                longer_won.append(1.0 if ab == "A" else 0.0)
        swap_rate = consistent / valid_swaps if valid_swaps else 0.0
        first_pos_rate = win_first / (2 * valid_swaps) if valid_swaps else 0.5
        len_r = _pearson_r(len_diffs, longer_won)
        swap_stats = {
            "n_swaps": valid_swaps,
            "swap_consistency": round(swap_rate, 4),
            "position_a_win_rate": round(first_pos_rate, 4),
            "length_bias_r": len_r,
        }
        if swap_rate < min_swap:
            findings.append(f"position-swap-instability: {swap_rate:.4f} (<{min_swap})")
        if len_r is not None and abs(len_r) > max_len_r:
            findings.append(f"verbosity-bias: r={len_r} (|r|>{max_len_r})")

    return {
        "n_ratings": len(rating_rows),
        "raw_agreement": raw_agree,
        "cohens_kappa": kappa,
        "pabak": pabak,
        "quadratic_weighted_kappa": qwk,
        "krippendorff_alpha_interval": alpha,
        "swap_audit": swap_stats,
        "issues": findings,
        "calibrated": not any(not f.startswith("small-calibration-sample") for f in findings),
    }


def _row_text(row: dict[str, Any]) -> str:
    for key in ("text", "query", "prompt"):
        val = row.get(key)
        if isinstance(val, str):
            return val
    return ""


def _ngrams(tokens: list[str], n: int) -> set[tuple[str, ...]]:
    if len(tokens) < n:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def check_leakage(
    train_rows: list[dict[str, Any]],
    eval_rows: list[dict[str, Any]],
    ngram: int = 5,
    max_jaccard: float = 0.50,
) -> dict[str, Any]:
    train_items = []
    for idx, r in enumerate(train_rows):
        raw = _row_text(r)
        toks = WORD_RE.findall(raw.lower())
        train_items.append((r.get("id", f"train-{idx}"), " ".join(toks), _ngrams(toks, ngram)))

    overlaps: list[dict[str, Any]] = []
    for idx, r in enumerate(eval_rows):
        eid = r.get("id", f"eval-{idx}")
        toks = WORD_RE.findall(_row_text(r).lower())
        norm = " ".join(toks)
        eg = _ngrams(toks, ngram)
        for tid, tnorm, tg in train_items:
            if not norm or not tnorm:
                continue
            exact = norm == tnorm
            union = len(eg | tg)
            jacc = (len(eg & tg) / union) if union else 0.0
            if exact or jacc >= max_jaccard:
                overlaps.append({
                    "eval_id": eid,
                    "train_id": tid,
                    "exact": exact,
                    "ngram_jaccard": round(jacc, 4),
                })

    return {
        "train_count": len(train_rows),
        "eval_count": len(eval_rows),
        "ngram": ngram,
        "max_jaccard_threshold": max_jaccard,
        "overlap_count": len(overlaps),
        "overlaps": overlaps,
        "clean": len(overlaps) == 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cmp = sub.add_parser("compare", help="Compare paired baseline vs candidate JSONL runs.")
    p_cmp.add_argument("--baseline", type=Path, required=True)
    p_cmp.add_argument("--candidate", type=Path, required=True)
    p_cmp.add_argument("--k", type=int, default=3)
    p_cmp.add_argument("--bootstrap", type=int, default=2000)
    p_cmp.add_argument("--seed", type=int, default=42)
    p_cmp.add_argument("--require-sig", action="store_true", help="Exit 1 unless candidate beats baseline at p<0.05 & 95% CI > 0.")
    p_cmp.add_argument("--json", action="store_true")

    p_jdg = sub.add_parser("judge", help="Evaluate LLM-as-judge calibration, swap stability, and verbosity bias.")
    p_jdg.add_argument("--ratings", type=Path, required=True)
    p_jdg.add_argument("--swaps", type=Path)
    p_jdg.add_argument("--min-kappa", type=float, default=0.70)
    p_jdg.add_argument("--min-swap", type=float, default=0.90)
    p_jdg.add_argument("--max-len-r", type=float, default=0.20)
    p_jdg.add_argument("--json", action="store_true")

    p_lkg = sub.add_parser("leakage", help="Detect exact/n-gram overlap between train/few-shot and eval splits.")
    p_lkg.add_argument("--train", type=Path, required=True)
    p_lkg.add_argument("--eval", type=Path, required=True)
    p_lkg.add_argument("--ngram", type=int, default=5)
    p_lkg.add_argument("--max-jaccard", type=float, default=0.50)
    p_lkg.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "compare":
            result = compare_runs(load_jsonl(args.baseline), load_jsonl(args.candidate),
                                  k=args.k, n_bootstrap=args.bootstrap, seed=args.seed)
            exit_code = 1 if (args.require_sig and result["claim_status"] != "SIGNIFICANT_IMPROVEMENT") else 0
        elif args.cmd == "judge":
            swaps = load_jsonl(args.swaps) if args.swaps else None
            result = evaluate_judge(load_jsonl(args.ratings), swaps,
                                    min_kappa=args.min_kappa, min_swap=args.min_swap, max_len_r=args.max_len_r)
            exit_code = 0 if result["calibrated"] else 1
        else:
            result = check_leakage(load_jsonl(args.train), load_jsonl(args.eval),
                                   ngram=args.ngram, max_jaccard=args.max_jaccard)
            exit_code = 0 if result["clean"] else 1
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(result, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
