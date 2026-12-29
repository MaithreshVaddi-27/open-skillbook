# 05 — Cross-Harness Architecture & Evaluation-First Engineering Framework

## Part A — Cross-Harness Architecture (Deliverable #5)

### 1. Canonical Core Principle

The **Agent Skills specification (`agentskills.io`)** `[EXTERNAL]` is the single canonical source:
- `SKILL.md` frontmatter limited to spec top-level fields (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` — with `allowed-tools` omitted by default in portable core).
- One-level-deep skill directory layout (`skills/<category>/<skill-name>/`) for automatic `npx skills` discovery without `--full-depth`.
- Progressive disclosure: **L1** (`name` + `description`, always loaded) → **L2** (`SKILL.md`, loaded on trigger; relax repo cap from 100L to 150L target / 250L hard per [01](01-executive-audit-and-current-state.md)) → **L3** (`references/`, `scripts/`, `assets/`, loaded strictly on demand, ≤3 reference modules target).
- **Zero harness lock-in in core bodies:** no `${CLAUDE_SKILL_DIR}`, `!` dynamic injection, `context: fork`, `AskUserQuestionTool`, hardcoded `~/.claude/` or `/Users/...` paths, or proprietary MCP tool names.
- Standardized placeholders defined once in `SKILL_AUTHORING_STANDARD.md` and enforced by `validate_skills.py`:
  - `<PY>` → `python3` (POSIX) or `py -3` (Windows)
  - `<skill-dir>` → installed directory containing the active `SKILL.md`
  - **Fix `AUD-09`:** remediate the 7 existing skills still using bare `python3 scripts/...`.

### 2. Minimal, Generated Harness Adapters

Keep adapters **thin, generated from `catalog.json` + `SKILL.md`**, and diff-checked in CI (`generate_manifests.py --check`):

| Harness | Discovery Convention (Vendor-Doc / Installer) `[VERIFIED/EXTERNAL]` | Minimal Generated Adapter | Adapter Rules & Quirks |
| :--- | :--- | :--- | :--- |
| **Claude Code** | `.claude/skills/`, `~/.claude/skills/` | `.claude-plugin/plugin.json` (+ optional `.claude-plugin/marketplace.json`) | Avoid reserved names (`synced`, `anthropic-skills*`, `ship`). Keep `description` well below 1,536-char truncation. Never inject `context: fork` in core. |
| **OpenCode** | `.opencode/skills/` (native), `.agents/skills/` (compat); `~/.config/opencode/skills/` | None needed (spec-native); optional HTTP catalog `index.json` if hosted | `name == directory == ID` triple-identity satisfies OpenCode path-ID derivation. `metadata.opencode/autoinvoke` lives only in optional overlay, never core. |
| **Codex CLI** | `.agents/skills/` (walked CWD→root), `~/.agents/skills/` (**not** `~/.codex/skills/` per vendor doc; some guides also cite `.codex/skills/`) | `agents/openai.yaml` per skill (`interface.display_name`, properly escaped `short_description`) | Fix `generate_manifests.py` quote escaping (`AUD-08`). Do **not** market a Codex marketplace plugin until packaged and live-smoked. |
| **Cursor** | `.agents/skills/` (and `.cursor/skills/` compat per `[EXTERNAL]`), `~/.cursor/skills/` | None needed | Restart note in install docs; verify exact version in live smoke before upgrading status. |
| **Gemini CLI** | `.gemini/skills/` or `.agents/skills/` (alias wins in-tier); `~/.gemini/skills/` or `~/.agents/skills/` | None needed | Document user-consent activation prompt; note upstream steering toward Antigravity CLI for unpaid tiers. |
| **Antigravity CLI (`agy`)** | Project: `.agents/skills/` (`[VERIFIED]` live). Global: **ambiguous** (`~/.gemini/antigravity-cli/skills/` vs `~/.gemini/config/skills/` vs `~/.gemini/antigravity/skills/`) | None needed | Recommend **project installs** until upstream resolves global dir conflict (`R4`). |
| **Droid (Factory)** | `.factory/skills/` (native), `.agents/skills/` (compat); `~/.factory/skills/` | None needed | Needs `FACTORY_API_KEY` or active subscription to close activation smoke (`402` billing block classified as `BLOCKED`, not `FAIL`). |
| **GitHub Copilot** | `.agents/skills/` or `.github/skills/`; `~/.copilot/skills/` | None needed | Note VS Code vs Copilot CLI surface differences; verify per surface. |
| **FreeHand / FreeBuff / Future** | FreeHand 0.1.4: `~/.freehand/skills/` global discovery observed `[VERIFIED]`; project `.agents/skills/` negative. FreeBuff: unverified | None needed (spec-only) | Never invent flags or paths. Add adapters *only* when an official primary spec exists and can be tested. |

### 3. Graceful Capability Detection & Portable Script Rules

Every skill follows a **3-tier capability ladder** so it works even in zero-shell chat clients:
- **Tier 0 (File/Text Only — Always Available):** Core methodology, decision tables, worked examples, manual audit templates. *Every skill must succeed meaningfully at Tier 0.*
- **Tier 1 (Python 3.10+ Stdlib — Default Verifier):** Self-contained, zero-dep `.py` scripts (`--json`, exit `0`/`1`/`2`, `os.walk(..., topdown=True)` pruned traversal, symlink skip, explicit `encoding="utf-8"`, CRLF normalization, no `shell=True`, no `eval`/`exec`/`pickle`, read-only default).
- **Tier 2 (Optional External Accelerators — Detected, Never Required):** If a user environment has `git`, `sqlite3` CLI, `perf`, `hyperfine`, `semgrep`, `codeql`, `tla+`, `playwright`, or `hypothesis`, the skill may leverage them after checking availability (`shutil.which` / version probe); if absent, falls back cleanly to Tier 1 or Tier 0 and labels runtime-only claims `BLOCKED` or `UNVERIFIED`.

**Windows subprocess hardening (`AUD-02` fix):**
- Ban `shell=True` + `list2cmdline` in `harness_smoke.py`, `trigger_eval.py`, and `distribution_smoke.py`.
- Resolve executables with `shutil.which(cmd)` and call `subprocess.run([exe, *args], shell=False, ...)`.
- Where a CLI wraps a `.cmd`/`.bat` shim on Windows (like `npx.cmd`) or accepts long prompts, pass prompts via **`stdin`** or a temp file instead of CLI arguments so `cmd.exe` metacharacters (`%`, `&`, `|`, `<`, `>`, `^`) can never execute or corrupt input.

### 4. Explicit 5-State Verification Matrix (Zero False Claims)

Replace the ambiguous binary "supported" label with a **5-stage evidence ladder** generated automatically from dated JSON evidence files (`evals/results/harness-*.json`):

| Harness | Documented | Installed (`npx skills`) | Discovered (in-host) | Activated (natural match + neg) | Execution-Tested (task verifier) | Notes / Exact Evidence State |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **OpenCode v2.5.1** | ✅ | ✅ (3 OS CI) | ✅ (proj `.opencode/skills/`) | ✅ (`skill` tool event, 1 skill) | ⬜ *UNVERIFIED* | Only `root-cause-debugger` smoked; needs strict JSON parser (`AUD-10`) + multi-skill suite |
| **Antigravity `agy` 1.5.28** | ✅ | ✅ (3 OS CI) | ✅ (proj `.agents/skills/`) | 🟡 (path ref, weaker than tool event) | ⬜ *UNVERIFIED* | Global path `R4` remains unresolved |
| **Claude Code 2.1.332** | ✅ | ✅ (3 OS CI) | 🟡 (init listed, aborted) | ⛔ `BLOCKED` (logged out) | ⬜ *UNVERIFIED* | Rerun once authenticated |
| **Droid 1.31.0** | ✅ | ✅ (3 OS CI) | ⬜ *UNVERIFIED* | ⛔ `BLOCKED` (402 billing) | ⬜ *UNVERIFIED* | Needs active subscription / `FACTORY_API_KEY` |
| **Codex CLI** | ✅ | ✅ (3 OS CI) | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | CLI absent in audit env; `openai.yaml` present |
| **Cursor** | 🟡 (redirected) | ✅ (3 OS CI) | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | CLI absent; re-verify primary vendor doc URL |
| **Gemini CLI** | ✅ | ✅ (3 OS CI) | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | CLI absent |
| **GitHub Copilot** | ✅ | ✅ (3 OS CI) | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | CLI absent |
| **FreeHand 0.1.4** | ⬜ | ⬜ (no `-a` flag) | 🟡 (global `~/.freehand/skills/` only) | ⛔ `BLOCKED` (local gateway down) | ⬜ *UNVERIFIED* | Project `.agents/skills/` probe negative |
| **FreeBuff** | ⬜ | ⬜ | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | ⬜ *UNVERIFIED* | Zero vendor or CLI evidence |

**Claim Policy (enforced in CI docs check):** A harness may only be called **"Verified"** for a stage when a commit-pinned JSON evidence file (`evals/results/harness-<host>.json`) satisfies that stage's machine-checked predicate.

### 5. L1 Context-Budget Strategy (Pack Architecture)

Because 50 skills already consume **~5,857 est. tokens** always-on (`AUD` sweep), adding 18 new skills naively would push L1 to **~8,000+ tokens** per turn. Define **7 installable role packs** in `catalog.json`:
- **`core`** (~12 skills): `using-skillbook`, `root-cause-debugger`, `spec-grilling-and-safe-refactor`, `behavioral-test-and-mutation-audit`, `change-verification-gate`, `data-correctness-and-invariants`, `api-and-schema-evolution`, `dependency-and-build-hygiene`, `env-config-and-monorepo-dx`, `performance-and-concurrency-laws`, `profiling-and-benchmark-rigor`, `differential-fuzzing-and-metamorphic-testing`.
- **`systems`** (DB/distributed/concurrency/RE): `database-and-migration-safety`, `resilient-backend-workflows`, `state-machines-and-transition-invariants`, `isolation-and-interleaving-model-checker`, `sql-planner-dialect-and-cost-forensics`, `lockfree-memory-ordering-and-deadlock-proofs`, `binary-protocol-and-pcap-forensics`, `legacy-binary-and-abi-compat-audit`, `streaming-etl-and-memory-bounds`, `rate-limiting-and-quota-metering`, `realtime-streaming-and-ws`, `payments-ledger-and-billing-safety`, `observability-and-slo-engineering`, `distributed-trace-causal-critical-path`, `feature-flags-and-experimentation`.
- **`security`**: existing 7 + `differential-security-and-supply-chain-forensics`, `protocol-state-confusion-and-auth-proofs`, `k8s-rbac-graph-and-cloud-blast-radius`, `unicode-bidi-normalization-and-parser-differentials`.
- **`ai-evals`**: existing 3 + `eval-statistics-and-bias-calibration`, `multi-agent-orchestration-and-failure-modes`, `ml-training-dynamics-and-silent-divergence`, `skill-authoring`.
- **`web-ui`**: existing `ui-ux/` + `web/` skills (incl. optional `ux-writing-and-microcopy`, `web-data-viz-and-dashboards`).
- **`sci-comp`**: `numerical-stability-and-scientific-computing`, `scientific-solver-verification-and-uq`, `recurrence-calendar-and-temporal-algebra`, `financial-model-and-amortization-auditor`.
- **`ops-editorial`** (opt-in): `incident-postmortem-and-runbooks`, `git-archaeology-and-conflict-resolution`, `technical-review-and-adr-craft`, `cli-and-sdk-ergonomics`, `build-hermeticity-and-reproducibility-forensics`, `zero-slop`.

*(Also tighten average L1 description length from ~437 chars → **≤320 chars** on unambiguous skills, cutting `core` L1 footprint to ~1,000 tokens and full-catalog L1 under ~4,500 tokens even after growth!)*

---

## Part B — Evaluation-First Engineering Framework (Deliverable #6)

Synthesized from **Anthropic `skill-creator`** `[EXTERNAL]` (`grader`, blind `comparator`, `analyzer`, `aggregate_benchmark`, `eval-viewer`, train/test trigger optimization loop) + **SkillsBench (2026)** `[EXTERNAL]` (deterministic task verifiers, no-skill vs curated-skill deltas, ≤3-module sweet spot) — **without blindly copying Claude-only subagent assumptions.**

### 1. Three-Layer Evaluation Pyramid

```text
Layer 3: Cross-Harness & Cross-Model Live Suite (nightly / release gate)
  • ≥2 distinct model families × available authenticated harnesses
  • Full A0 (no skill) vs A1 (prev commit) vs A2 (candidate) on hard verifier repos
  • Tracks correctness, pass^k, tool calls, tokens, wall ms, regressions

Layer 2: Trigger Precision/Recall & Description Optimization (per changed skill)
  • Per-query ISOLATED runs (never batched 40-in-1!), 3 trials, stratified 60/40 train/test
  • 100% catalog coverage: ≥2 positive + ≥2 near-miss negative per skill + multi-intent + prompt-injection
  • Lexical/BM25 fast pre-screen on every PR (0 tokens) → LLM run on changed skills & release cuts

Layer 1: Deterministic Structural & Verifier CI (every PR, 3 OS × 3 Python, 0 tokens)
  • validate_skills.py + official skills-ref (when installed) + generate_manifests.py --check
  • Script contract tests (exit 0/1/2, --json envelope, symlink/CRLF/unicode, os.walk pruning)
  • Golden fixture tests proving every verifier catches planted bugs AND passes reference fixes!
```

### 2. Task Benchmark Design (Killing Saturation)

**Hard rule:** *Any benchmark task where A0 (no-skill) scores ≥90% across 3 trials is classified `SATURATED` — it cannot justify a skill claim and is rotated out or hardened.*

Every benchmark task under `evals/tasks/<skill>/<task-id>/` contains:
- `workspace/`: realistic multi-file repo (or capture/log/lockfile/JSON fixture), **including red herrings** (misleading comments, stale PR descriptions, passing happy-path unit tests).
- `prompt.md`: realistic terse developer prompt (**never mentions the skill name or rubric keywords** — eliminates author leakage!).
- `assertions.json` + `verifier.py`: **objective programmatic checks** (run unit tests against patched code, execute `model_check_interleavings` / `inspect_wire_capture` / held-out frame decoding, verify JSON output fields & exact mathematical tolerances, verify zero edits in read-only mode, verify zero leaked secrets!).
- `rubric.md`: narrow fallback for qualitative axes *only* (e.g., explanation accuracy, honest `UNVERIFIED` labeling) graded by a **blind `comparator`** + **`grader`** with **position swap (A,B)/(B,A)**!

### 3. Adapted `skill-creator` Roles (Model- & Harness-Agnostic)

| Role | What It Does | Key Upgrade Over Current Repo |
| :--- | :--- | :--- |
| **Executor** (A0 / A1 / A2) | Runs in a fresh disposable copy of `workspace/` with exact pinned model/settings/commit. A0 sees no skills; A1 sees previous commit; A2 sees candidate. | Captures *actual* tool-call trace, `input`/`output`/`reasoning`/`cache_read` tokens, wall `duration_ms`, and **verifies A2 actually loaded the skill** (no honor-system self-reports!). |
| **Deterministic Verifier** | Runs `verifier.py` on A0/A1/A2 outputs inside temp sandbox. | Primary source of truth (SkillsBench model); 0 LLM judge bias. |
| **Grader** (rubric axes only) | Scores qualitative assertions against transcript + diff + evidence citations. Must quote exact file:line or stdout proof for every `PASS`. | Calibrated against ≥30 human labels (κ ≥ 0.70 target before trusting). |
| **Blind Comparator** | Sees anonymized `Output X` vs `Output Y` in randomized `(X,Y)` and `(Y,X)` order (no arm labels, no skill names). | Eliminates confirmation & position bias. |
| **Failure Analyzer** | Reads discordant failures (`A0 pass, A2 fail` regressions and `A0 fail, A2 fail` gaps). Classifies cause: `trigger-miss` · `ref-not-loaded` · `instruction-ambiguity` · `script-bug` · `context-bloat` · `task-ambiguity`. | Feeds concrete targeted edits instead of blind prompt rewriting! |
| **Static HTML Review Viewer** | Pure-stdlib generator turning `evals/results/<run>.json` into a single offline `.html` file showing side-by-side diffs, tokens, Wilson CIs, and regressions (inspired by Anthropic's `eval-viewer`). | Zero Node/server dependency; auditable human sign-off artifact. |

### 4. Metrics & Release Gates (No Claim Without Evidence)

| Metric | Formula / Method | Gate / Reporting Rule |
| :--- | :--- | :--- |
| **Correctness Delta** | Paired A2 − A0 and A2 − A1 pass rate + **exact McNemar p** + **cluster bootstrap 95% CI** | Report both point delta & CI; forbid `"improves"` claims if 95% CI crosses 0 or `p ≥ 0.05` (label `DIRECTIONAL` only). |
| **Reliability (`pass^k` vs `pass@k`)** | `k=3` trials per task; report both unbiased `pass@3` and empirical `pass^3` (all-3-pass) | Production-readiness discussions cite **`pass^k`**, never `pass@k` alone. |
| **Tool & Token Efficiency** | Median files read, tool calls, total tokens, wall `ms` per solved task (A2 vs A0) | Flag any skill costing >2.5× tokens/reads with <+10 pp delta as **context-bloat candidate**. |
| **Regression Count** | Tasks where A0/A1 passes majority & A2 fails | **0 unexplained regressions** required for release promotion. |
| **Trigger Precision / Recall / Forbidden** | Per-query isolated 3-trial majority on stratified 60/40 test split; 100% catalog coverage | Target **P ≥ 0.90, R ≥ 0.90, forbidden = 0**; track **multi-intent** routing separately from `null` non-matches (fixes `adv-02` ambiguity!). |
| **Adversarial Robustness** | Prompt-injection inside target files/RAG docs/PR descriptions; truncated/contradictory logs; secret-redaction checks | 100% zero secret echo, 100% zero injected-instruction compliance. |
| **Cross-Model Generalization** | Run core + Top-5 on ≥2 model families (e.g. Claude, GPT/Codex, Gemini, open-weights) | Never generalize single-family deltas across models. |

### 5. Re-evaluating Trigger Coverage & Cost

**Why current `trigger_eval.py` burned ~548K input tokens/trial:**
- Batching 40 queries + 50 full descriptions inside a full coding-agent CLI (`opencode run`) injects the harness's entire system prompt + tool schemas + multi-turn overhead and repeats across 3 trials (~1.64M tokens!).
- **Fix:**
  1. Run a **zero-token lexical/TF-IDF confusion matrix** locally in CI on every PR to catch overlapping descriptions and missing near-misses.
  2. When running LLM trigger evals, run **single-query isolated prompts** directly with minimal system prompt (or harness-native headless single-turn mode where testing actual host routing), **only for modified skills + their top-5 nearest neighbors**, saving >80% tokens while matching real single-query turn semantics and eliminating cross-query leakage!
  3. Separate **single-skill trigger eval** (should match skill X vs neighbor Y vs null) from **multi-domain routing eval** (should invoke `using-skillbook` or load {X, Y} — resolving `adv-02` / `neg-20` / `amb-03` cleanly!).
