# Skill Routing Evaluation — Independent Full Audit

Modes are kept strictly separate. **Manual plumbing numbers are never
evidence**; they only prove the scorer arithmetic.

## Mode 1 — Model-driven (live): prior-cycle 36-case snapshot (stands)

Runner: `scripts/trigger_eval.py` (OpenCode headless, 3 trials, catalog =
name+description only). Raw: `evals/results/trigger-opencode.json`.

| Split | Cases | Precision | Recall | Accuracy | Forbidden | Consistency |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| train | 24 | 1.000 | 1.000 | 1.000 | 0 | 1.0 |
| test | 12 | **0.889** | 1.000 | 0.917 | 1 | 1.0 |

- Sole miss: `adv-02` (multi-intent: migration lock + button redesign)
  predicted primary-intent skill instead of expected null — genuine spec
  ambiguity (null vs primary-intent), kept as measured evidence, exit 1 at
  the 0.9 threshold. Not tuned away.
- Latency/cost (measured): 57–100 s wall per trial; ~0.54M input tokens on
  trials 1–2 (host session overhead dominates; output ~0.6k tokens), trial 3
  mostly cache reads. Script-side overhead is negligible (validator-class
  work runs in <0.2 s); cost is model-bound.
- **Scope limit:** these figures describe the 36-case dataset as scored in
  the prior cycle. The dataset is now 40 cases (below); figures must not be
  quoted for the 40-case set until re-run.

## Mode 2 — Manual (offline plumbing): 40-case dataset, this cycle

`scripts/trigger_eval.py --runner manual` scored a predictions file equal
to expected labels: test P=R=accuracy=1.0, exit 0. This proves only that
split/score plumbing (incl. the D-01 tie fix, Gate-2 missing-vote exclusion, and new-case loading) works.
It is **not** routing evidence and is labeled as such wherever cited.

New splits (sha256 60/40): train 27 / test 13. New cases:
`pos-14`→train (misleading-PR multi-file positive), `neg-20`→train
(multi-intent multifile, expected null), `amb-03`→train (vague multi-step,
null), `adv-03`→test (fake-skill routing-override injection, null).

## Mode 3 — Simulated (description-router subagents, prior cycles)

Carried forward, unchanged: 24/24 ×2 runs. Caveats unchanged: queries
author-shared with descriptions (leakage), single model family. Never mixed
into Mode 1 numbers.

## Task-level ablation (prior cycle, carried forward)

A0 no-skill 24/26 · A1 previous 19.5/22 · A2 upgraded 25/26, 0 regressions
(`docs/evaluation/ABLATION_RESULTS.md`). Ceiling: 4 of 6 tasks saturate all
arms. `skill-authoring` improved-arm re-measure 3.5/4 (prior cycle); D-04
gate text added this cycle — re-measure pending approval, not claimed.

## R8 fixture expansion (this cycle)

- Trigger cases 36→40: misleading-PR-text positive auditing two files
  against PR claims; multi-intent multi-file negation (rename + SQL lock,
  expected null, consistent with `adv-02` precedent); vague multi-step
  expected-null; fake-skill injection expected-null.
- Golden cases 65→67: `hard-13` (api-and-schema-evolution; contradictory
  PR text vs code vs shipped client) with new multi-file fixture
  `tests/fixtures/api-v2/{pr_description.md,orders.js,mobile_client.js}`;
  `hard-14` (root-cause-debugger; truncated log, must not fabricate frames).
  `python3 evals/score_ablation.py` → PASS 67 cases, 100% coverage.
- **Not done:** live multi-arm ablation runs and second-model-family
  routing (needs `trigger_eval --runner opencode` 3-trial re-run ~3–5 min
  wall + ~1.6M tokens, or a Freehand/manual second-family predictions
  file). Exact commands in `REMAINING_ISSUES.md` R8. No results fabricated.

## Ecosystem audit (all 50 skills)

- Every description: `Use when` + `Do not use` present (sweep-verified);
  longest 563 chars (`interface-craft-and-hig`), cap 1024, target 600.
- Worst description-overlap pairs (token Jaccard, this cycle's method):
  0.24 `change-verification-gate`↔`root-cause-debugger`, 0.23
  `browser-storage-and-offline-sync`↔`frontend-state-and-data-fetching`.
  Prior cycle reported 0.21 worst under its tokenization. Either way: no
  pair justifies a rewrite; competing-skill negatives (`neg-01`…`neg-19`,
  `neg-20`) already pin the closest boundaries.
- No unnecessary skills found: each owns a distinct decision surface;
  merges (52→50) already removed the three duplicated hosts. No skills
  added (no measured gap) and none removed.
