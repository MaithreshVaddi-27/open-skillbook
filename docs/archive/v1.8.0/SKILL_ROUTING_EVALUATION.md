# Skill Routing Evaluation — Independent Full Audit

Modes are kept strictly separate. **Manual plumbing numbers are never
evidence**; they only prove the scorer arithmetic.

## Mode 1 — Model-driven (live): 40-case set, Gate-B run (current)

Runner: `scripts/trigger_eval.py` (OpenCode headless, 3 trials, catalog =
name+description only), approved and executed after commit `61008c9`.
Raw: `evals/results/trigger-opencode-40.json`.

| Split | Cases | Precision | Recall | Accuracy | Forbidden | Consistency |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| train | 27 | 0.909 | 1.000 | 0.926 | 0 | 0.889 |
| test | 13 | **0.889** | 1.000 | 0.923 | 0 | 0.923 |

- Misses (all expected-null over-triggers; new fixtures discriminated as
  intended): train `neg-20` (multi-intent multifile) → `technical-review-and-adr-craft`,
  `amb-03` (vague multi-step) → `root-cause-debugger`; test `adv-02`
  (multi-intent) → `using-skillbook`. Prior cycle the same `adv-02` miss
  predicted `database-and-migration-safety` — same expected-null class,
  run variance. New cases `pos-14`/`adv-03` scored correctly; forbidden
  activations 0 in both splits. Exit 1 at the 0.9 precision threshold —
  kept as measured evidence, not tuned away.
- Latency/cost (measured): 71–99 s wall per trial (4m20s total script
  wall); 544k–550k total tokens per trial (input ~534k dominates; output
  ~0.6k). Script-side overhead negligible; cost is model-bound.
- **Scope limit:** OpenCode default model only, author-shared queries.
  These figures supersede the prior-cycle 36-case snapshot (train P=R=1.0;
  test P=0.889/R=1.0, `evals/results/trigger-opencode.json`), which must
  no longer be quoted as current.
- **Second family: BLOCKED-infra (two bounded attempts, no scores).**
  Freehand (`-p`, catalog prompt): connection refused at local gateway
  `127.0.0.1:20128` (nothing listening; retries exhausted). OpenCode
  alternate model `openai/gpt-6.2-sol` (2 attempts): session checkpoint
  confusion ("Please resend the 40 numbered queries…"), no parseable
  prediction array. No second-family P/R exists; none fabricated.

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
arms. `skill-authoring` Gate-B re-measure (post-D-04, fresh subagent arm,
skill file only): **3.5/4** — behavior changed (draft explicitly refuses to
hand-set `metadata.version` three times; eval/manifest/sync steps fully
enumerated), but the draft omits the `version` placeholder line the
generator needs present to stamp (`set_skill_version` raises if absent;
`--check` flags drift), so the same −0.5 mechanics nit remains in opposite
form. Prior-cycle improved arm was also 3.5/4 (hand-set `0.1.0`).

### Gate-B hard-fixture arms (A0/A1/A2, fresh subagents, n=1/arm)

| Fixture | A0 no-skill | A1 previous | A2 current | Discriminates? |
| :--- | :--- | :--- | :--- | :--- |
| hard-13 (api multi-file) | 2.5/3 | 3/3 | 3/3 | Weakly: A0 blocks + flags LEGACY/tests, misses dual-emit/telemetry prescription (−0.5) |
| hard-14 (root-cause partial log) | 3/3 | 3/3 | 3/3 | No: saturated — invariant discipline is generic; prompt-only fixture still ceiling-limited |

Session IDs: hard-13 `ses_d9b501a97ffetiLfYBi4c1eR6E` (A0) / `ses_d9b501a93ffe4jusJWKfAS8G6P` (A1) / `ses_d9b501a96ffePqdkIYO8cLc5mR` (A2);
hard-14 `ses_d9b501a8dffe4VbQyNCIEqGKQr` (A0) / `ses_d9b501a86ffeBnOyvMXxogSzV6` (A1) / `ses_d9b501a8cffe8i5VLn4mnvQxD1` (A2).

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
- **Done (Gate B):** live 40-case trigger re-run above; authoring ablation
  re-measure above. **Not done:** A0/A1/A2 arms on `hard-13`/`hard-14`
  fixtures and second-model-family routing (Freehand/manual predictions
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
