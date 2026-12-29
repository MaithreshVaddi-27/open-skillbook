# 06 — Phased Implementation Plan, Risks, Trade-offs & Unresolved Questions

## 1. Phased Implementation Plan (Deliverable #8)

Every phase has explicit dependencies, concrete file scopes, and **binary acceptance criteria**. Do **not** start Phase 1+ until Phase 0 is green and approved.

```mermaid
flowchart LR
    P0["Phase 0: Hotfixes & Truth Sync"] --> P1["Phase 1: Eval & Harness Engine"]
    P1 --> P2["Phase 2: Deepen & Upgrade Existing Core"]
    P1 --> P3["Phase 3: Top-5 Flagship Specialist Skills"]
    P2 --> P4["Phase 4: Cross-Harness Verification & Packs"]
    P3 --> P4
    P4 --> P5["Phase 5: Backlog #6–#18 (Evidence-Gated)"]
```

### Phase 0 — Contract Hotfixes & Truth Synchronization
- **Goal:** Eliminate every confirmed defect (`AUD-01`..`AUD-04`, `AUD-08`..`AUD-10`) and make all docs tell one consistent story.
- **Dependencies:** Maintainer approval of this roadmap (Q1–Q8 below).
- **Scope:**
  - Fix P0-only exit code & unify JSON envelope (`count`, `findings`, `schema_version`) in `audit_numerical_hazards.py`, `audit_regex_and_parsing.py`, `audit_finops_iac.py`, `audit_fixtures_and_pii.py`, `audit_interface_craft.py`, `audit_browser_storage.py`, `audit_crypto_usage.py`, `eval_retrieval.py`.
  - Fix `audit_project.py` (per-auditor `timeout`, pruned `os.walk`, tighter `iac`/`yaml` detection, register eligible auditors or document `targeted-cli` in `catalog.json`).
  - Fix Windows `shell=True` + `list2cmdline` in `harness_smoke.py`, `trigger_eval.py`, `distribution_smoke.py` (`AUD-02`).
  - Fix `harness_smoke.py` strict JSON tool-event parsing & OS-normalized path checks (`AUD-10`).
  - Fix `api-and-schema-evolution/SKILL.md:34` enum contradiction (`AUD-04`).
  - Fix 7 hardcoded `python3 scripts/` paths (`AUD-09`).
  - Fix `generate_manifests.py` frontmatter-scoped version stamping, quote escaping, dynamic category discovery (`AUD-08`).
  - Sync `README.md` (`v1.8.0`, CI runs, `audit_resilient.py`, `check_verification_evidence.py`), `HARNESS_SUPPORT_MATRIX.md`, `QUALITY_SCORECARD.md`, `TARGET_ARCHITECTURE.md`; move 12 historical `docs/release/*` snapshots to `docs/archive/v1.8.0/`.
  - Add `tests/test_script_contracts.py` testing **every** registered auditor with P1-only, P0-only, clean, CRLF, unicode, and symlink fixtures! Expand `tests/test_validate_skills.py`. Replace 5 hardcoded test counts with invariant checks.
- **Acceptance Criteria (binary):**
  - `python3 scripts/validate_skills.py`, `generate_manifests.py --check`, `audit_project.py .`, `unittest` all exit `0` across Ubuntu/macOS/Windows × Python 3.10/3.12/3.13.
  - Zero `P0`-only exit bugs: every registered auditor returns exit `1` on a P1-only synthetic fixture and `audit_project.py` completes with `complete: true`.
  - Zero `shell=True` calls in `scripts/*.py`.
  - Zero conflicting harness/version statements between `README.md`, `HARNESS_SUPPORT_MATRIX.md`, and `plugin.json`.

### Phase 1 — Evaluation-First Infrastructure
- **Goal:** Build the non-saturating, statistically rigorous measurement harness *before* writing new skills (so every new skill proves Δ over A0!).
- **Dependencies:** Phase 0.
- **Scope:**
  - Build `evals/runners/analyze_eval_runs.py` (exact McNemar, Wilson CI, cluster bootstrap, `pass@k`/`pass^k`, judge κ/α/swap/verbosity, leakage n-gram check — prototype of Top-5 #4's engine!).
  - Refactor `scripts/trigger_eval.py` to single-query isolated runs + zero-token lexical confusion pre-screen; expand `evals/trigger-cases.jsonl` from **40 → ≥120 queries** covering **50/50 skills** (≥2 pos + ≥2 near-miss neg for core/overlap clusters, separate `multi_intent` class fixing `adv-02`).
  - Build `evals/runners/run_ablation.py` (fresh temp workspace, A0/A1/A2, enforces real tool-trace activation verification, captures tokens/wall ms, writes commit-pinned JSON) + offline HTML viewer (`render_review.py`).
  - Build `scripts/_common.py` for repo scripts (pruned `os.walk`, safe subprocess helper, canonical JSON validator).
  - Relax `validate_skills.py` `--max-lines` to 150 target / 250 hard (pending Q2) and validate nested `references/**/*.md` links + backticked ref paths + case-insensitive uniqueness.
- **Acceptance Criteria (binary):**
  - **100% (50/50)** skills have ≥1 positive and ≥1 negative trigger case.
  - Offline test suite verifies exact McNemar, Wilson CI, κ/α, and isolated trigger parser against known textbook vectors.
  - Run baseline **A0** across ≥10 hard multi-file fixtures; verify mean A0 < **60%** (proving fixtures actually discriminate, unlike v1.8.0's 92.3%!).

### Phase 2 — High-ROI Existing-Skill Upgrades & Pruning
- **Goal:** Convert the weakest regex scripts into AST/semantic engines and trim bloat/context cost.
- **Dependencies:** Phase 1 (to measure A1 vs A2 deltas!).
- **Scope:**
  - Upgrade `diff_wire_contracts.py` (`$ref`, `allOf`/`oneOf`/`anyOf`, `items`, params — closes `AUD-03`).
  - Upgrade `audit_resilient.py` (Python `ast` + scoped tokenizers — closes `AUD-05`).
  - Upgrade `audit_crypto_usage.py` (positional `iv`/`nonce`, `AnnAssign`, constant-var tracking, reversed JS compare, PBKDF2/CBC checks — closes `AUD-05`).
  - Upgrade `audit_numerical_hazards.py` (`dtype` variable tracking, shifted-exp env tracking — closes `AUD-05`).
  - Upgrade `check_verification_evidence.py` (structured JSON manifest verification — git SHA existence, exit-code match, skip counts).
  - Upgrade `lint_migrations.py` (PG transaction block tracking + MySQL/SQLite dialect modes) and `audit_state_machines.py` (AST transition-table extraction).
  - Deepen flagship refs: `root-cause-debugger`, `spec-grilling-and-safe-refactor`, `behavioral-test-and-mutation-audit` (add temp-copy Python AST mutant smoke!), `skill-authoring` (version placeholder mechanics).
  - Tighten verbose L1 descriptions toward ≤320 chars; introduce `catalog.json` role packs (`core`, `systems`, `security`, `ai-evals`, `web-ui`, `sci-comp`, `ops-editorial`).
  - Migrate 30+ remaining skill scripts from `rglob("*")` to pruned `os.walk` (`AUD-06`).
- **Acceptance Criteria (binary):**
  - Every upgraded script beats its v1.8.0 version on new real-world adversarial regression fixtures (0 regressions, measured precision/recall reported).
  - Full-catalog L1 description chars reduced by **≥20%** (`23,428` → `≤18,700`) without dropping trigger recall below 0.90.
  - Self-reported `monorepo` fixture benchmark (`10k` files in `node_modules/`) completes `audit_project.py` in `<3s`.

### Phase 3 — Top 5 Flagship Specialist Skills (Innovation Wave 1)
- **Goal:** Ship the 5 highest-ROI, verifier-backed specialist skills from [04](04-top-5-technical-designs.md) — **one skill PR at a time, gated on measured A2 > A0 delta**.
- **Dependencies:** Phase 1. (Can run in parallel with Phase 2.)
- **Order:**
  1. `isolation-and-interleaving-model-checker` (`15/15`) — highest universal backend/distributed delta.
  2. `eval-statistics-and-bias-calibration` (`14/15`) — immediately reuses Phase 1 `analyze_eval_runs.py` engine; hardens repo's own evals!
  3. `differential-security-and-supply-chain-forensics` (`14/15`) — huge daily PR/security impact.
  4. `binary-protocol-and-pcap-forensics` (`14/15`) — unmistakable showcase of deterministic stdlib engineering.
  5. `differential-fuzzing-and-metamorphic-testing` (`14/15`) — strengthens testing across every domain.
- **Acceptance Criteria (per skill, binary):**
  - Passes `validate_skills.py`, `skills-ref` (if installed), `generate_manifests.py --check`, flag/clean/adversarial unit tests, and security review (no `shell=True`, no `eval`, bounded input caps).
  - ≥2 positive + ≥2 near-miss trigger queries scored on isolated runner (P ≥ 0.90, R ≥ 0.90, forbidden = 0).
  - Hard verifier-backed A0 vs A2 benchmark (≥3 tasks × 3 trials): **positive delta with reported exact McNemar p & bootstrap 95% CI**, `pass^3` reported, and 0 secret/injection failures.

### Phase 4 — Cross-Harness Verification, Second Model Family & Distribution
- **Goal:** Close `R2` (live host evidence), refresh `skills.sh` registry (`R10`), verify second model family (`R8`).
- **Dependencies:** Phases 2–3, plus authenticated CLI access (owner action).
- **Scope:**
  - Execute `harness_smoke.py` + 3-task execution suite across all available authenticated hosts (OpenCode, `agy`, Claude Code, Droid, Codex, Cursor, Gemini CLI, Copilot).
  - Run core + Top-5 benchmarks on **≥2 distinct model families**; publish commit-pinned evidence JSON + auto-generated `HARNESS_SUPPORT_MATRIX.md`.
  - Refresh/re-index `skills.sh` listing (confirm 50+ current skills, 0 retired skills).
  - Evaluate Codex marketplace packaging once Codex CLI is available for live smoke (`R11`).
  - Document Antigravity global path resolution once upstream clarifies `R4` (else keep project-only guidance).
- **Acceptance Criteria (binary):**
  - Every `Activated` / `Execution-Tested` checkmark in `HARNESS_SUPPORT_MATRIX.md` links to a commit-pinned JSON evidence file inside `evals/results/`.
  - At least **2 model families** reported separately (no cross-family averaging hiding regressions).

### Phase 5 — Evidence-Gated Innovation Wave 2 (Backlog #6–#18)
- **Goal:** Build P1 backlog items (`#6`–`#13`) first, then P2 (`#14`–`#18`) — strictly one skill at a time, **one-in-one-out / pack-scoped** so default `core` context never bloats.
- **Dependencies:** Phase 3 proving the Top-5 skill model delivers significant `A2 − A0` deltas on hard verifier benchmarks.
- **Acceptance Criteria:** Same per-skill gate as Phase 3; if any Wave-1 skill fails to beat A0 significantly after 1 failure-analysis iteration, pause growth and fix methodology first.

---

## 2. Risks, Trade-offs & Mitigations

| Risk | Likelihood / Impact | Trade-off | Mitigation |
| :--- | :---: | :--- | :--- |
| **Pure-stdlib ceiling on deep parsers** (`YAML`, `TS/JS AST`, `SQL`, `DWARF`) | High / Med | Staying stdlib-only keeps zero-dep installability, but regex/subset parsers have edge-case gaps vs `tree-sitter`/`sqlglot`/`pyyaml`/`z3`. | Document exact grammar subset limits in every script's `Limitations`; detect optional accelerators (Tier 2) gracefully; never claim "full parser" when subset. |
| **Catalog L1 bloat hurting trigger accuracy** | High / High | More specialist skills increase coverage but dilute attention & add ~450 chars/skill to every turn. | Role packs (`catalog.json`), ≤320-char descriptions, single-query trigger CI, and strict one-in-one-out discipline for `core`. |
| **Model-capability drift erodes skill value** | High / Med | As frontier models improve each year, today's low-A0 tasks saturate (already happening in v1.8.0!). | Re-run A0 baseline every major model release; archive/demote saturated skills automatically rather than hoarding obsolete prompt text. |
| **Cost & latency of multi-trial, multi-model evals** | High / Med | `n=10+ × 3 trials × 2 models × 3 arms` costs real tokens/time (vs current 0-token CI). | 3-layer pyramid: 0-token lexical/verifier CI on every PR; LLM runs only on changed skills + nightly/release gates; isolated single-query prompts cut trigger cost >80%. |
| **Security risk in executable/differential skills** (`run_metamorphic_diff.py`, `inspect_wire_capture.py`) | Med / High | Running user target code or parsing untrusted binaries creates RCE/DoS surfaces. | Read-only static default; explicit `--allow-exec` gate + temp-dir subprocess timeouts/byte caps; zero `eval`/`exec`/`shell=True`/`pickle`; symlink skipping everywhere. |
| **Over-engineering `audit_project.py` vs standalone skills** | Med / Med | Wiring 40+ auditors into one scan increases false-positive noise and runtime. | Gate auditors by actual import/content markers (not bare `.yaml`/`.py`), enforce per-auditor timeout, classify `targeted-cli` vs `auto-scan` explicitly. |
| **Single-author eval leakage / confirmation bias** | Med / High | Same author writes skill + hard fixtures + rubrics (already noted in v1.8.0!). | Prefer deterministic programmatic verifiers (`verifier.py`), blind swapped `comparator`, and external/real-world bug commits (anonymized) for held-out test sets. |
| **Third-party license contamination** | Low / High | Copying security/authoring text from CC-BY-SA-4.0 repos (`trailofbits/skills`) violates MIT licensing. | Strict provenance rule in `THIRD_PARTY_NOTICES.md`: link/reference only; original text & code only. |
| **Unverified external harness API drift** | High / Med | CLI flags/paths change frequently (`skills@1.10.1`, `agy`, `freehand`, `codex`). | Pin installer CLI version in CI; auto-generate matrix from dated evidence JSON; never assert support without live run. |

---

## 3. Verified Facts vs. Hypotheses vs. Recommendations Ledger

| Category | Key Entries |
| :--- | :--- |
| **`[VERIFIED]`** | 50 skills / 44 scripts (10 AST, 34 regex/JSON) / 32 registered (28 run on self) / 111/111 tests PASS / 23,428 L1 chars / median 777 ref words / 26/50 zero trigger / 31/50 zero positive trigger / 40-case run test P=0.889 (~548K tok/trial) / A0 24/26 vs A2 25/26 (`ABLATION_RESULTS.md`) / **live-reproduced `AUD-01`** exit-2 bug on 4 auditors (+2 latent) / `AUD-02` Windows `shell=True` + `list2cmdline` / `AUD-03` missing `$ref` / `AUD-04` `api-and-schema-evolution:34` contradiction / `AUD-06` 37 scripts `rglob` + no timeout / `AUD-09` 7 bare `python3 scripts/` / doc drift in `README.md`, `HARNESS_SUPPORT_MATRIX.md`, `QUALITY_SCORECARD.md`, `TARGET_ARCHITECTURE.md`. |
| **`[EXTERNAL]`** | SkillsBench (2026): curated skills +16.6 pp (33.9%→50.5%), self-generated −1.3 pp, ≤3-module sweet spot; Anthropic `skill-creator` components (`run_loop`, `grader`, blind `comparator`, `analyzer`, `aggregate_benchmark`, `eval-viewer`, description optimizer); Agent Skills spec (`agentskills.io`) `<500` lines / `<5,000` tok; harness discovery paths (Claude, OpenCode, Codex, Cursor, Gemini CLI, Copilot, Droid). |
| **`[HYPOTHESIS]`** | Expected A0→A2 deltas for the 18 proposed skills; hypothesis that 2026 saturation in existing skills stems from high-baseline checklist content rather than execution flaws; hypothesis that tightening L1 descriptions ≤320 chars will reduce L1 tokens ≥20% without losing recall; hypothesis that pack-based installs improve real-world activation precision. *(All must be tested in Phases 1–3 before making capability claims!)* |
| **`[RECOMMENDATION]`** | Execute Phases 0→5 strictly in order; relax `SKILL.md` cap (150 target / 250 hard); switch to isolated single-query trigger evals; adopt AST/algorithmic stdlib engines over regex; introduce 7 role packs; ship Top 5 skills with deterministic verifiers gated on statistical significance; archive 12 historical `docs/release/*` snapshots. |

---

## 4. Unresolved Questions Requiring Maintainer Approval (Final Gate)

Before any Phase 0 code or doc edits begin, please confirm decisions on:

1. **Q1 — Phase 0 Hotfixes:** Approve fixing `AUD-01`..`AUD-04`, `AUD-06`, `AUD-08`..`AUD-10` and archiving `docs/release/` snapshots into `docs/archive/v1.8.0/` as the first PR?
2. **Q2 — `SKILL.md` Line Budget:** Keep the strict 100-line cap, or relax to **150-line target / 250-line hard cap** for complex procedural/specialist skills (staying well inside the spec's 500-line guidance)?
3. **Q3 — Role-Pack Taxonomy & Optional Skills:** Approve organizing installs into 7 role packs (`core`, `systems`, `security`, `ai-evals`, `web-ui`, `sci-comp`, `ops-editorial`) — and should `zero-slop`, `ux-writing-and-microcopy`, `web-data-viz-and-dashboards`, and `incident-postmortem-and-runbooks` move out of `core` into optional packs (keeping paths unchanged for `npx skills` compatibility)?
4. **Q4 — Merge/Prune Scope:** Should Phase 2 evaluate merging `git-archaeology-and-conflict-resolution` bisect overlap and `technical-review-and-adr-craft` PR review overlap (gated on trigger evals), or keep all 50 leaf skill names stable?
5. **Q5 — Top-5 Innovation Wave Ordering:** Confirm the Top 5 selection and order (`isolation-and-interleaving-model-checker` → `eval-statistics-and-bias-calibration` → `differential-security-and-supply-chain-forensics` → `binary-protocol-and-pcap-forensics` → `differential-fuzzing-and-metamorphic-testing`), or swap in any P1 item from [03](03-innovation-backlog.md) (e.g., `sql-planner-dialect-and-cost-forensics`, `ml-training-dynamics-and-silent-divergence`, `k8s-rbac-graph-and-cloud-blast-radius`)?
6. **Q6 — Tier-2 Optional Accelerators:** Should specialist skills remain strictly Tier-0/Tier-1 stdlib, or actively support *detected* optional accelerators (e.g., `tree-sitter`, `sqlglot`, `hypothesis`, `semgrep`, `z3`) when already installed in a user's environment?
7. **Q7 — Live Eval Budget & Model Families:** Which authenticated CLIs / model families are available for Phase 1 & Phase 4 live benchmarks (e.g., OpenCode, `agy`, Claude Code after login, Codex CLI, API key for second family)? What per-release token/time budget is acceptable for live trigger + ablation runs?
8. **Q8 — New Category Directory vs Existing 6:** Keep `binary-protocol-and-pcap-forensics` and `legacy-binary-and-abi-compat-audit` under `engineering/` (preserving the existing 6 category dirs), or introduce a 7th category `systems/` (note: `npx skills` handles any 1-level category automatically, though `generate_manifests.py` and `ALLOWED_CATEGORIES` would update)?
