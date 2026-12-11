# Final Quality Report — continuous-quality cycle (post-v1.8.0)

## Addendum — Independent full audit (baseline `e49ae33`, supersedes verdict scope)

**Verdict: CONDITIONAL** for the catalog as software (50 skills, runners,
distribution); **FAIL is not warranted** — no code defect blocks the
release — but **PASS for full 10-harness support is not warranted** either:
2 PASS, 2 BLOCKED (auth), 6 UNVERIFIED (incl. Freehand activation). Five
evidence-backed defects fixed in this wave (tie nondeterminism +
missing-vote handling, harness-detector false-pass, validator
negative-scope gap, authoring-gate version note, stale doc counts);
registry staleness (D-06) documented upstream, not fixed repo-side.
Post-fix gates: validator 50/50, **110/110 tests**, umbrella 0/28,
distribution 9/9. Committed as `61008c9`; CI run 48762610795 12/12 success (https://github.com/MaithreshVaddi-27/open-skillbook/actions/runs/48762610795). Gate-B live 40-case eval: test P=0.889/R=1.0 (see SKILL_ROUTING_EVALUATION.md). Gate-3 completion: hard-13/hard-14 arms run (hard-13 A0 2.5/3 vs A1/A2 3/3; hard-14 saturated 3/3); second-family attempts BLOCKED-infra (Freehand gateway refused; alt-model checkpoint failure — no scores); Droid now billing-blocked 402 (detector fix D-07); registry re-fetch unchanged stale. Tests now 111/111. Merged to `main` (fast-forward to `3c2e2b4`, maintainer-approved); main CI run 48767786651 12/12 success (https://github.com/MaithreshVaddi-27/open-skillbook/actions/runs/48767786651). Remaining open items are credential/upstream-gated only (see REMAINING_ISSUES).
R8 fixtures expanded (trigger 40, golden 67, multi-file fixture) with live
re-scoring explicitly pending approval. Detail:
`INDEPENDENT_FULL_AUDIT.md`, `DEFECT_REGISTER.md`, `SKILL_ROUTING_EVALUATION.md`,
`CROSS_HARNESS_EVIDENCE.md`, `SECURITY_AND_PORTABILITY_AUDIT.md`.

---

**Verdict: CONDITIONAL (unchanged boundary, stronger evidence).**
Every locally-fixable defect found this cycle is fixed and tested; the
remaining conditions are credential/host availability (Claude Code and
Droid logins, absent CLIs) and upstream CLI behaviour — none silently
claimed as passing. Change-set committed as `0dcd6c8` on
`review/skillbook-quality-audit` (branch only, `main` untouched) and
verified by dispatched CI run 48753435527 (12/12 success).

## Baseline verification (Phase 1)

Supplied baseline matched reality: clean tree at `7ba42be`, `main` CI
green (48746076460, 12/12), branches intact. Harnesses actually present:
OpenCode, Claude Code (not logged in), Droid (no credentials),
Antigravity CLI (`agy`). Absent: Codex, Cursor, Gemini CLI, Copilot,
Freebuff, FreeHand.

## Gap closure outcomes

| Gap | Outcome | Evidence |
| :--- | :--- | :--- |
| R2 in-host activation | **Partially closed** | OpenCode PASS (strict skill-tool-event detection, match+nomatch), Antigravity PASS (project `.agents/skills/`, loaded-skill reference), Claude/Droid UNVERIFIED-auth (clean exit-2 evidence, detector false-positive found and fixed), rest absent-CLI UNVERIFIED. `scripts/harness_smoke.py` makes this reproducible |
| R4 Antigravity global conflict | **Investigated, unresolved upstream** | Fake-HOME probes lose auth; real-HOME probes time out against a huge global catalog (planted files cleaned up, verified). Project path live-verified — guidance: project installs |
| R5 `skills update` hang | **Reproduced, upstream** | 45 s timeout stall at banner with `GIT_TERMINAL_PROMPT=0` + closed stdin. Workaround (re-`add`) stands |
| R9 trigger-eval runner | **Built and live-run** | `scripts/trigger_eval.py`: split, 3 trials, P=R=1.0 train+test, timing captured, results in `evals/results/trigger-opencode.json`; scorer semantics bug found by first run and fixed with regression test |

## Skill quality (Phase 2)

- `skill-authoring`: explicit completion gate added; ablation re-measured
  3/4 → **3.5/4** (−0.5 residual: draft hand-sets generated `version`).
- Description-overlap sweep: worst pair Jaccard 0.21 → no rewrites
  justified; churn avoided deliberately.
- No new skills (no measurable gap justified one); no skills removed.

## Evaluation (Phase 4)

Trigger runner as above; prior ablation stands (A2 25/26, 0 regressions).
New scripts unit-tested (104/104 tests total, +5). Token overhead:
trigger trials ~27–45 s wall each (model-bound, not script-bound);
harness smokes report per-run token usage in raw host output
(e.g. agy match run: 75,631 total tokens incl. cache reads).

## Gates at handoff (all executed this cycle)

validator 50/50 · evals 65 PASS · manifests OK · umbrella audit 0/28 ·
**104/104 tests** · distribution smoke (unchanged script, still 9/9
local logic; not re-run this cycle — CI evidence from run 48746076460
stands for the committed tree; new scripts are CI-pending until push).

## Scorecard deltas

- Live host activation: 🔴 → 🟡 (2 hosts live-PASS at project scope).
- Activation P/R: 🟡 remains (runner now real + live-perfect, but
  self-authored queries / single model family caveats persist).
- Totals recount: 12 proven · 3 partial · 1 unproven (registry/plugin
  publishing) + 6 absent/auth-blocked harnesses inside the partial row.

## Recommended next action

Maintainer review of `0dcd6c8` on `review/skillbook-quality-audit`;
merge to `main` only on explicit approval (CI via branch dispatch is
already green). Separately: log in to Claude Code/Droid and rerun
`harness_smoke.py` to close R2 fully; install Codex/Gemini CLIs if
those rows matter.
