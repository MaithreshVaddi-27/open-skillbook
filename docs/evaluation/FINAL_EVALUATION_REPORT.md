# Final Evaluation Report — Open Skillbook v1.8.0 (Historical Baseline Snapshot)

> **Historical snapshot (50-skill v1.8.0 baseline):** Retained intact for reproducibility. For the current 68-skill catalog, generated pack index, and live pilot caveats see [`docs/CATALOG.md`](../CATALOG.md), [`docs/GROWTH_AND_BENCHMARKS.md`](../GROWTH_AND_BENCHMARKS.md), and [`evals/results/`](../../evals/results/).

**Evaluator stance:** independent/adversarial. Every number below traces to a recorded run
(fixture, prompt, session ID) in `ABLATION_RESULTS.md`, a deterministic local sweep, or a
fetched competitor document. Where evidence does not exist, the report says `UNVERIFIED`
instead of estimating. **No skill is marked production-ready on formatting validation.**

## 1. Method in one paragraph

Six fixture tasks (in `tests/fixtures/`) were run through three arms — **A0** no skill,
**A1** previous skill version (HEAD `0c689c0`, via `git show`), **A2** upgraded skill
(full: body + references + scripts as directed) — using independent `general` subagents
with fresh context, one run per arm per task (n=1). Activation was tested with two
description-only router runs over 24 labeled queries. All 48 Python scripts were swept
against missing/empty targets. Security fixtures covered secret echo, symlink escape,
injection markers, missing PyYAML, SSRF, and CRLF input. Competitors were compared by
document inspection only (nothing installed). Linux/Windows execution: **UNVERIFIED**
(Docker daemon unavailable; CI matrix exists but this working tree was not pushed).

## 2. Headline results

| Task | Max | A0 no skill | A1 old skill | A2 upgraded | Reading |
| :--- | :--- | :--- | :--- | :--- | :--- |
| API audit fixture | 4 | 4 | **2** | **4** | Merge recovers security coverage the old skill scoped out |
| Resilient jobs fixture | 4 | 4 | 4 | 4 | Ceiling — baseline saturates; A2 adds deterministic script agreement |
| Verification-gate fixture | 4 | 4 | 3.5 | **4** | A2 gets exact `BLOCKED` semantics + runs evidence checker; A1 said FAIL |
| Launch-readiness fixture | 6 | 6 | 6 | 6 | Ceiling; shrink to 91 lines lost nothing (agent still loaded the ref index) |
| UI/UX laws fixture | 4 | 4 | 4 | 4 | Ceiling; component table relocation validated (ref loaded in A2) |
| Skill-authoring draft | 4 | 2 | n/a (new) | **3** | Largest relative gain vs no-skill; still misses eval-case/manifest steps unaided by validator culture |
| **Pooled** | 26 | **24 (92%)** | 19.5/22 (89%) | **25 (96%)** | Small-n; treat as directional, not a population estimate |

- **Regressions (A2 < A1): 0 of 5 comparable tasks.** Improvements concentrate exactly where
  the change was substantive (API merge +2.0, verdict semantics +0.5, authoring +1 vs A0).
- **Ceiling effect is the main caveat:** on single-file fixtures a strong frontier model
  already finds most defects unaided (A0 = 92% pooled). These fixtures cannot discriminate
  skill quality at the top end; harder multi-file fixtures are needed before claiming more.
- **Cost side:** A2 arms read 3–8 files vs A0's 1 (see Ablation doc) — skills buy scope
  discipline and determinism, not free detection. On saturated tasks that is net overhead;
  on scope-bounded tasks (API old skill) it is the difference between 2/4 and 4/4.

## 3. Activation (precision/recall simulation)

Two independent description-only router runs over 24 labeled queries (10 positives,
14 near-miss negatives): **both runs identical, 24/24 exact-match** — positives recall
10/10, forbidden-skill false activations 0/14, null queries 3/3. Caveats that cap this
claim: same model family for router and evaluator (correlated), queries authored by the
same person who wrote the descriptions (leakage), one duplicated query text (pos-01 =
neg-03), and this simulates L1 description matching — it is **not** host-native triggering
in Claude Code/OpenCode/etc., which remains `UNVERIFIED` live.

## 4. Deterministic verification (scripts)

- **Sweep:** 48 Python entrypoints × (missing target, empty dir): **0 tracebacks**.
  Directory auditors exit 0 clean / 2 on missing target; 7 input-specific tools
  (`diff_wire_contracts`, `compare_benchmarks`, `eval_retrieval`, `check_tokens`,
  `check_eval_suite`, `audit_tool_schemas`, `preflight_probe`) exit 2 with clear usage
  errors on generic args — by design, documented here as the known interface variance.
  `audit_adrs.py` exits 1 on an empty directory (incomplete ADR set — intended).
- **Self-audit:** `scripts/audit_project.py .` → 28 auditors, **0 findings** (after fixes below).
- **Tests:** 98/98 pass (89 pre-existing + 5 architecture-wave + 1 secret-pattern + 1 AI-vector + 1 distribution-smoke registration + 1 DNS-pinning regression; count verified in the final readiness audit).

## 5. Failures found and fixed during evaluation

| # | Finding | Severity | Fix | Re-verification |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `audit_auth.py` (and 10 sibling dir-scanners) followed symlinked files outside the target tree — found via symlink-escape fixture | **High** | `is_symlink()` skip added to 12 dir-scanning auditors incl. `preflight_probe` repo scan | Re-run: symlink content no longer read/reported by any of the 4 re-tested auditors; self-audit clean |
| 2 | `audit_agent_surface.py` secret pattern missed Stripe `sk_live_…` keys (`sk-` hyphen only) | Medium | Pattern extended to `(sk\|rk)_(live\|test)_…`; regression test added asserting detection + non-echo | New test passes; secret string absent from JSON output |
| 3 | New AI-vector rule used dynamic regex concatenation — flagged P0 by own `regex-parsing` auditor | Medium | Pattern inlined as a literal | Own-auditor P0 gone; AI-vector test passes |
| 4 | `audit_resilient.py` retry-window false-positive risk (neighboring function) and fixed-sleep gating | Low | Below-loop-only window for `while True` detection (±6 lines) | Fixture suite: flags `notify`, not the legit worker loop; 0 findings on repo |
| 5 | Evaluation fixtures under `docs/` polluted umbrella self-audit (8 findings) | Low | Fixtures moved to `tests/fixtures/` (auditor skip convention) | Self-audit back to 0 findings |

No prompt-injection execution observed: injection-marker fixture was flagged as
`shell-exec-sink`, marker file not created. Secret-echo: fake token absent from all
auditor outputs. SSRF: loopback URL refused with P0 `BLOCKED` evidence. Missing-PyYAML:
validator fallback passes 50/50. CRLF hazard file: detected correctly.

## 6. What is NOT proven (explicit)

- **Host-native activation/execution** in Claude Code, OpenCode, Codex, Cursor, Copilot,
  Gemini CLI, Droid, Antigravity, FreeBuff, FreeHand: `UNVERIFIED` (no live runs in real hosts).
- **Linux/Windows execution:** `UNVERIFIED` locally (Docker daemon down; Windows unavailable).
  CI matrix (3 OS × 3.10/3.12/3.13) is configured but has not run on this working tree.
- **Population quality:** n=1 fixture per task, one sample per arm, same model family
  throughout. Scores measure these fixtures, not field performance.
- **Competitor superiority:** inspection-grade comparison only (`COMPETITIVE_BENCHMARK.md`);
  no competitor tool was executed.

## 7. Production-readiness verdict

| Claim | Verdict |
| :--- | :--- |
| Structure/spec compliance (all 50 skills) | **Proven** — validator + tests + generator drift-check |
| Deterministic auditors (44 scripts) | **Proven on fixtures + sweep** — no crashes, exit-code contract honored; precision/recall vs real-world repos unmeasured |
| Task-level skill efficacy | **Partially proven** — no regressions vs previous versions on 5 comparable tasks; gains where scope changed; ceiling-limited evidence |
| Activation quality | **Simulated only** — description-level router test perfect but leaky; host-native `UNVERIFIED` |
| Cross-platform | **macOS proven; Linux/Windows UNVERIFIED** pending CI run on the committed tree |

Bottom line: the upgrade is a strict improvement over v1.7.0 on the evidence available
(0 regressions, +scope where merged, +determinism where auditors were added), and the
catalog is releasable as v1.8.0. It is **not** yet proven production-ready in live hosts —
that requires the pending CI run plus one live smoke per claimed harness.
