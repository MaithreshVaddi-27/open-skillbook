# Defect Register — Independent Full Audit (baseline `e49ae33`)

Severity: **P1** = can flip a verdict/evidence claim · **P2** = wrong or
nondeterministic result in a bounded surface · **P3** = doc/contract drift.
Every fix below is uncommitted pending maintainer approval (no commit/push
without approval). Regression tests were run RED→GREEN where applicable
(tie defect demonstrated across `PYTHONHASHSEED` values before the fix).

| ID | Sev | Defect | Evidence | Root cause | Fix (files) | Regression test | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| D-01 | P2 | `trigger_eval.py` majority ties resolve nondeterministically; omitted predictions voted as null | Same 1-1-1 votes returned `None` under seeds 0,1,3 but `b-skill` under seed 2 (pre-fix demo); Gate-2 demo: one prediction + one omission scored `None` (omission tied as null vote) | `max(set(votes), key=votes.count)` picks arbitrary winner on equal counts; `t.get(id)` conflated missing with explicit null | `scripts/trigger_eval.py`: count votes over trials that predicted the case, tie → `null` (no majority → no activation); clear-majority behavior unchanged | `test_score_tie_breaks_to_null_deterministically` + `test_missing_prediction_does_not_vote_null`; 5-seed check all `None` | FIXED (incl. Gate-2 D-01b) |
| D-02 | P2 | `harness_smoke.py` counts bare skill-name substring as *invocation* for agy/droid | Match prompt asks the host to list skills first, so listing alone contains the name; a listed-but-never-loaded skill would PASS | Text-host branch returned `SKILL_NAME in text`; docstring claimed bare mentions don't count, code disagreed | `scripts/harness_smoke.py`: text hosts require installed-path fragment (`<host project path>/<skill>`); structured hosts unchanged. Prior agy PASS cited a path reference, so the true positive still satisfies the stricter detector | `tests/test_harness_smoke.py` (tool-event vs bare mention; path vs bare list) | FIXED |
| D-03 | P3 | `validate_skills.py` enforces `Use when` but not negative scope in descriptions | Code inspection: only `use when` checked; CONTRIBUTING requires WHAT+WHEN+`Do not use`. All 50 skills comply today (sweep), so this is a latent contract gap, not a live violation | Validator predates the negative-scope rule; router test checks body-wide substring (weaker than description-level) | `scripts/validate_skills.py`: description must contain `do not use` | `tests/test_validate_skills.py` (missing → error; complete → clean); full validator still 50/50 | FIXED |
| D-04 | P3 | `skill-authoring` completion gate omits "leave `metadata.version` to the generator" (REMAINING R16) | Ablation draft hand-set `0.1.0`, −0.5 (prior cycle, SKILL_EVALUATION_REPORT); `grep -c metadata.version` = 0 in gate | Gate enumerated manifest regeneration without the hand-edit prohibition | `skills/engineering/skill-authoring/SKILL.md` gate bullet 2 appended (same line count, 58 lines) | Validator + manifest `--check` green; ablation re-run pending maintainer approval (not claimed) | FIXED (text); Gate-B re-measure 3.5/4 — placeholder-line mechanics nit remains (see REMAINING R16) |
| D-05 | P3 | Stale counts/status in active docs | README claimed "98 tests … first-CI-run … still pending" vs measured 104 tests + 3 green CI runs; FINAL_QUALITY_REPORT/SECURITY report said 103/103 vs commit-message/scorecard 104/104 | Reports written mid-cycle, counts moved after final test added; README status line never updated after CI went green | `README.md` release-status line rewritten (no fragile test count; CI runs cited); `103/103`→`104/104` in the two cycle reports | Counts re-derived: 104 pre-fix tests / 110 post-fix (incl. Gate-2 D-01b test); validator + tests green | FIXED |
| D-06 | P3 | skills.sh registry listing stale: shows 52 skills incl. 3 retired (`web-motion-engineering`, `api-contract-and-security-audit`, `cloud-finops-and-cost-guardrails`), missing `skill-authoring`; 59 installs | Live fetch `https://skills.sh/MaithreshVaddi-27/open-skillbook` this cycle (closes "never checked") | Registry snapshot predates the 52→50 merge + `skill-authoring` addition; refresh cadence is upstream, no repo-side trigger found | None repo-side (GitHub-source installs unaffected). Documented in cross-harness report + REMAINING R10 | Re-fetch after next index refresh; verify 50 + `skill-authoring` present, retired absent | OPEN (upstream) |
| R4 | P1* | Antigravity global skills path conflict (vendor doc vs installer table) | Prior probes: fake-HOME loses auth; real-HOME timed out 240–300 s vs huge global catalog. Not re-probed this cycle (cost) | Upstream ambiguity; no `agy` skills-list subcommand | Guidance stands: project installs (`.agents/skills/` live-verified). No safe repo-side resolution without a clean machine | Retest when CLI gains listing or on clean host | OPEN (upstream) |
| R5 | P1* | `npx skills update` hangs on local-path installs | Reproduced this cycle: fresh copy-install OK, then `GIT_TERMINAL_PROMPT=0 … update … </dev/null` stalls at `Updating root-cause-debugger…` past 20 s bound | Upstream CLI handling of `sourceType: local` updates | Workaround stands (re-`add` + lock-hash verify; install path re-verified this cycle). Registry installs untested for hang | Bounded 20 s probe in temp dir (evidence above) | OPEN (upstream) |
| R8 | P2 | Ablation ceiling: 4/6 tasks saturated all arms (n=1, single model family) | Prior ABLATION_RESULTS; trigger live run single-family (OpenCode default) | Fixtures single-file/easy; queries author-shared with descriptions | Fixtures expanded: trigger +4 (misleading-PR multi-file positive, multi-intent multifile null, vague multi-step null, fake-skill injection null), golden +2 (`hard-13` multi-file contradictory PR with new `tests/fixtures/api-v2/`, `hard-14` partial-log root-cause), counts 36→40 / 65→67 | `score_ablation.py` PASS (67, 100%); trigger manual plumbing scores perfect-prediction file (plumbing ≠ live evidence) | PARTIAL — 40-case live trigger done (test P=0.889/R=1.0); hard-fixture arms + second family pending |

\* R4/R5 are P1 for the affected *feature* (global Antigravity installs /
`skills update`), not for the catalog release: project installs and the
re-`add` workaround are verified working.

| D-07 | P2 | `harness_smoke.py` misclassifies billing-blocked hosts as FAIL (exit 1) instead of BLOCKED (exit 2) | Droid now returns `402 No active subscription found / Payment Required` (re-probed this cycle); none of the hard-coded auth markers matched | Auth-marker list predated the billing-block error shape; inline check untested | `scripts/harness_smoke.py`: `AUTH_ERROR_MARKERS` + `is_auth_error()` incl. subscription/payment markers | `test_auth_error_markers_cover_billing_block` | FIXED (Gate-3) |

## Explicit non-defects (checked, no change made)

- No description rewrites: worst token-Jaccard pair 0.24
  (`change-verification-gate` ↔ `root-cause-debugger`); prior-cycle method
  reported 0.21 worst — both far from confusion territory. Churn risked the
  measured routing behavior for zero demonstrated gain.
- `trigger_eval` P/R math (wrong-skill prediction counts FP+FN) verified
  correct for single-label multiclass; dataset-semantics fix from prior
  cycle confirmed present.
- No secrets, broken links, duplicate scripts, oversized bodies,
  unpinned actions, or license violations found (sweeps re-run).
