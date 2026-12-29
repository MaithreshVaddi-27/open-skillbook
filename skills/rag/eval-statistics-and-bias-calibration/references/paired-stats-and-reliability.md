# Paired Statistical Tests & Agent Reliability Metrics

## Exact Binomial McNemar vs. Naive Comparisons

Given paired binary outcomes on the *same* `n` tasks:
- `b` = baseline failed, candidate passed (`0 → 1`)
- `c` = baseline passed, candidate failed (`1 → 0`)
- Concordant pairs (`0→0`, `1→1`) inform overall pass rate and saturation, **not** preference significance.
- Exact two-sided p-value: `p = min(1, 2 * sum_{i=0..min(b,c)} C(b+c, i) / 2^(b+c))`. Avoid asymptotic χ² when `b + c < 25`.

## Wilson Score CI vs. Wald CI

Never use `p ± 1.96 * sqrt(p(1-p)/n)` (Wald CI collapses to `[0, 0]` at `0/10` and exceeds `[0, 1]` near extremes). Wilson score intervals stay bounded in `[0, 1]` and remain accurate for small `n`.

## `pass@k` vs. `pass^k`

- **`pass@k`:** `1 - C(n - c, k) / C(n, k)` — probability *at least one* of `k` tries succeeds (useful for code synthesis with test oracle / human retry).
- **`pass^k`:** empirical fraction of tasks where *all `k`* trials succeed (useful for autonomous production agents where one silent failure breaks the workflow).

## Task-Level Cluster Bootstrap & Saturation

- Always resample **tasks**, never individual `(task, trial)` rows.
- Report `saturated_ratio = (all_pass + all_fail) / n_tasks`; if `> 0.50`, replace/harden tasks before comparing top-end variants.
- Approximate paired `n` for 10 pp MDE at 80% power (`α = 0.05`) typically requires **~160–200** paired tasks when discordant rate is `0.20–0.25`.
