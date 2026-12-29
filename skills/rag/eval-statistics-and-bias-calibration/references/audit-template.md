# Evaluation Statistics & Judge Calibration Report

## Scope & Experimental Unit
- Baseline vs candidate artifacts: `<paths / commit SHAs>`
- Independent task clusters (`n_tasks`): `<int>` · Trials/task: `<int>`
- Engine commands: `<PY> <skill-dir>/scripts/analyze_eval_runs.py ... --json`

## Paired Comparison Results
| Arm | Majority Rate | Wilson 95% CI | `pass@k` | `pass^k` |
| :--- | :---: | :---: | :---: | :---: |
| Baseline | `<rate>` | `[lo, hi]` | `<p@k>` | `<p^k>` |
| Candidate | `<rate>` | `[lo, hi]` | `<p@k>` | `<p^k>` |

- Discordant pairs: `b=<0->1>`, `c=<1->0>` · Exact McNemar `p=<val>` · Cluster bootstrap 95% CI: `[lo, hi]`
- Claim status: `<SIGNIFICANT_IMPROVEMENT | SIGNIFICANT_REGRESSION | DIRECTIONAL_OR_INCONCLUSIVE>`
- Saturation: `<saturated_ratio>` (`all_pass=<n>`, `all_fail=<n>`) · Approx paired `n` for 10 pp @ 80% power: `<n>`

## Judge Calibration & Leakage Gates
- Agreement (`n=<n>`): raw `<po>` · κ `<k>` · PABAK `<pabak>` · QWK `<qwk>` · α `<alpha>`
- Swap stability: `<rate>` · Position-A win rate: `<rate>` · Length-bias `r`: `<r>`
- Leakage (`<ngram>`-gram Jaccard `>= <thr>`): `<overlap_count>` overlaps (`<PASS | FAIL | UNVERIFIED>`)

## Limitations / Unverified Scope
- `<semantic paraphrase checks | multi-coder >2 | cross-model generalization>`
