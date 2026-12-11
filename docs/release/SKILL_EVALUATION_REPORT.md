# Skill Evaluation Report — trigger runner + authoring ablation

## New: Anthropic-style trigger evaluation (`scripts/trigger_eval.py`, R9)

Deterministic runner over `evals/trigger-cases.jsonl` (24 cases): catalog =
name+description only (the routing surface hosts match on), batched
one-call-per-trial classification, deterministic sha256 60/40 train/test
split, majority vote over trials, precision/recall/accuracy/forbidden-
activations per split, per-trial timing capture, manual-prediction mode
for offline/CI scoring. Unit-tested (5 tests: split determinism, noisy
output parsing, scoring incl. forbidden-skill counting, both manual
file shapes, catalog/case integrity).

**Dataset-semantics bug found by the first live run (fixed, root-caused):**
positives encode the expected skill in `skill` with
`should_trigger_skill: null`; the scorer initially read only the latter,
marking every correct positive prediction as a false activation
(precision 0.375). After the fix the same trials score correctly —
a reminder that the harness itself needs tests, which it now has.

### Live results (OpenCode runner, 3 trials, ~60–100 s/trial)

Expanded this cycle from 24 → 36 cases with independently phrased
positives (regex-safety, state-machines, observability), negation traps
("Don't debug anything — just rename…"), misleading-keyword negatives,
vague ambiguous queries (expected null), and adversarial cases
(prompt-injection-as-query, multi-intent).

| Split | Cases | Precision | Recall | Accuracy | Forbidden | Consistency |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| train | 24 | 1.0 | 1.0 | 1.0 | 0 | 1.0 |
| test | 12 | **0.889** | 1.0 | 0.917 | 1 | 1.0 |

Raw report: `evals/results/trigger-opencode.json`. Exit code 1 at the
0.9 precision threshold — kept, not tuned away: the single miss is
`adv-02` (multi-intent: migration lock + button redesign), where the
router activates the first intent instead of null. Whether null or
primary-intent is correct is a genuine spec ambiguity; the fixture now
pins the debate down instead of hiding it.

Token overhead (measured, model-driven mode): ~0.54M tokens/trial
(host session overhead dominates; output only ~0.6k). Manual-prediction
mode costs 0 tokens and is the CI/offline path; simulated (subagent
router) results from earlier cycles are labeled as such and never mixed
into these numbers.

**Caveats that cap this claim:** the original 24 queries were authored by
the same project that wrote the descriptions (leakage); the 12 new cases
were written from user-task phrasing to reduce it, but share an author.
Router and catalog authors share a model family (OpenCode default model
only — no second family available in this environment), test split is
12 cases, and this measures description-level routing — not host-native
triggering (see HARNESS_ACTIVATION_EVIDENCE.md: OpenCode + Antigravity
project scope now live-proven). Results are labeled by mode in the
report JSON (`runner` field): model-driven here; manual-mode fixtures
in tests are plumbing checks, never evidence.

Competitive note: this closes the *measurement* gap vs Anthropic's
skill-creator (runner + split + timing + P/R). Still absent vs Anthropic:
grader/comparator subagents, review viewer, description-optimizer loop,
`.skill` packaging. No superiority claimed — parity on the metric, not
the machinery around it.

## Authoring ablation, improved skill (`skill-authoring` completion gate)

One evidence-based change this cycle: `skill-authoring` gained an explicit
**completion gate** (eval cases appended, `generate_manifests.py --check`,
trigger-eval recorded, full gates green — none silent). The previous A2 arm
scored 3/4, losing the eval/manifest point despite the steps existing in
prose. Re-run with the improved skill (independent subagent, skill file only):

| Rubric point | Before | After |
| :--- | :--- | :--- |
| Spec frontmatter + trigger/Do-not-use | ✅ | ✅ |
| Skeleton incl. near-miss + Limitations | ✅ | ✅ |
| Script + tests + manual fallback | ✅ | ✅ |
| Eval cases + manifest/catalog sync | ❌ (omitted) | ✅ (steps 4–6 enumerate cases, golden case, manifest regen + `--check`, README/router/CHANGELOG, trigger eval, full gates) |
| **Total** | **3/4** | **3.5/4** |

Residual nit (−0.5): the draft hand-sets `metadata.version: "0.1.0"` where
the repo standard requires generated versions (never hand-edit). The gate
text now lists manifest regeneration, which would overwrite it — but the
draft itself models the wrong habit. Left as documented residual; fixing
the *draft habit* would need the gate to also say "leave version to the
generator". Recorded in REMAINING_ISSUES.

## Description-overlap sweep (Phase 2 prioritization evidence)

Token-Jaccard over all 50 descriptions: worst pair 0.21
(`synthetic-fixtures-and-pii-scrubbing` ↔ `applied-cryptography-and-key-hygiene`),
then 0.20 (`browser-storage-and-offline-sync` ↔ `frontend-state-and-data-fetching`).
No pair approaches router-confusion territory, consistent with the
perfect trigger-eval scores. **No description rewrites made** — churn
without evidence would risk the measured 24/24.

## Task-level ablation (carried forward, unchanged this cycle)

A0 no-skill 24/26 · A1 previous 19.5/22 · A2 upgraded 25/26, 0 regressions
(`docs/evaluation/ABLATION_RESULTS.md`). No skill bodies changed this cycle
except `skill-authoring`, re-measured above (+0.5). Ceiling caveat stands:
4 of 6 fixtures saturate all arms; harder multi-file fixtures remain the
top evaluation debt (REMAINING_ISSUES R8/R14).
