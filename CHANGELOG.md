# Changelog

All notable changes to `open-skillbook` are documented here. Formats follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.9.0] - 2026-12-29

### Added
- **Generated discovery catalog, optional `uv` workflow & growth/architecture guide:**
  - Added [`docs/CATALOG.md`](docs/CATALOG.md), generated and drift-checked by `scripts/generate_manifests.py --check` (all 68 skills, 7 role packs with copyable `npx skills add` commands, script modes, L1 char budgets, reference depths, and verifier task links).
  - Added zero-runtime-dependency [`pyproject.toml`](pyproject.toml) (`requires-python = ">=3.10"`, `dependencies = []`, optional `dev` group with `pyyaml`/`ruff`) for contributors using `uv run`.
  - Added [`docs/GROWTH_AND_BENCHMARKS.md`](docs/GROWTH_AND_BENCHMARKS.md) documenting the measured Python-vs-`uv`-vs-Rust-vs-Go decision, honest positioning/evidence standard, zero-spam growth plan, reusable demos, and eval-gated next-wave specialist candidates.
- **Deepened 5 thinnest Wave 2 specialist reference suites** (`build-hermeticity-and-reproducibility-forensics`, `recurrence-calendar-and-temporal-algebra`, `distributed-trace-causal-critical-path`, `legacy-binary-and-abi-compat-audit`, `k8s-rbac-graph-and-cloud-blast-radius`).

### Changed
- **Parallelized `scripts/audit_project.py` & expanded `SKIP_DIRS`:** Added bounded `ThreadPoolExecutor` (`--jobs`, deterministic result ordering) cutting self-audit runtime on macOS from `6.491s` → `2.211s` (~2.9×) in pure stdlib Python; added `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `target`, and `coverage` to `SKIP_DIRS`.
- **Single-source `catalog.json` & validator enforcement:** Added `auditor_modes.auto_scan` (32 scripts) and classified all 8 previously unaccounted scripts under `auditor_modes.targeted_cli` (30 scripts, `62/62` total). `scripts/validate_skills.py` now validates `catalog.json` pack/script parity and supports YAML block scalars (`>`, `|`, `>-`, `|-`), quoted colons/hashes, and inline comments in its stdlib fallback parser.
- **Doc-locked harness matrix:** `scripts/render_harness_matrix.py` now generates and drift-checks the `GENERATED_HARNESS_MATRIX` block inside `docs/distribution/HARNESS_SUPPORT_MATRIX.md` from `evals/results/harness-*.json`.
- **Hardened 4 `evals/tasks/` verifiers against trivial cheating:** Blocked empty-Makefile pass (`march-native-date`), empty/deny-all IAM pass (`iam-passrole-chain`), altered-input loan pass (`loan-penny-xirr`), and SQL-comment bypass (`oncall-write-skew`).
- **Synced living docs & removed stray `.github/.DS_Store`:** Updated `README.md`, `CROSS_PLATFORM_GUIDE.md`, and added historical-snapshot banners to older v1.8.0 docs (`PRIORITIZED_SKILL_CATALOG.md`, `FINAL_EVALUATION_REPORT.md`, `SECURITY_TEST_REPORT.md`). Updated `scripts/trigger_eval.py` to print `test_single_intent` when multi-intent cases are present.

### Fixed
- **`diff_build_artifacts.py` DoS & parser-differential gaps:** Added archive member/size caps (`MAX_MEMBERS=5000`, `25 MB`/member, `100 MB` total), duplicate ZIP/tar entry detection (`archive-duplicate-entry`), tar symlink/hardlink & mode-bit drift checks, and `scan-config` checks for `gzip` without `-n` and non-UTC `TZ=` pins.
- **`audit_financial_math.py` negative allocation, float payment & schedule checks:** Fixed `allocate_hamilton` crashing on negative refunds/credit notes, replaced binary `float` payment calculation with 40-digit `Decimal` arithmetic, added row-by-row `schedule` array validation, and widened `check_xirr` segmented root bracketing (`[-0.9999, 100.0]`).
- **`trace_rbac_escalation.py` document-order, `RoleBinding`, `apps` & IAM `Deny` bugs:** Converted `analyze_k8s` to two-pass resolution (bindings appearing before roles are now caught), added `RoleBinding` and `apiGroups: ["apps"]` / `[""]` workload-create checks, honored unconditional explicit IAM `Deny` statements, expanded `PassRole` compute sinks (`ec2:RequestSpotInstances`, `sagemaker:CreateNotebookInstance`, `codebuild:CreateProject`), and downgraded scoped non-wildcard `iam:PassRole` chains to `P2`.
- **Deep audit & innovation roadmap (`docs/roadmap/`):** 7-document read-only audit and roadmap (`README.md`, executive audit with 10 verified defects `AUD-01`–`AUD-10`, 50-skill matrix, 18 differentiated specialist proposals, Top-5 technical designs, cross-harness/eval architecture, and Phases 0–5 plan).
- **Phase 1 — Evaluation-first infrastructure:** `evals/runners/analyze_eval_runs.py` (exact binomial McNemar, Wilson 95% CI, task-level cluster bootstrap, unbiased `pass@k` vs empirical `pass^k`, Cohen's κ/PABAK/QWK/Krippendorff's α, swap/verbosity bias, n-gram leakage), `evals/runners/run_ablation.py` (`verify-only`, `reference`, `command` modes with commit pinning & trace verification), `evals/runners/render_review.py` (HTML-escaped offline viewer), `scripts/_common.py` (repo-only helpers), `.skillbook-audit-ignore`, and 4 verifier-backed fixture tasks under `evals/tasks/`. Expanded `evals/trigger-cases.jsonl` to **113 queries covering 52/52 skills positively & negatively**, with zero-token `--runner lexical`, `--check-coverage`, and `--mode isolated` added to `scripts/trigger_eval.py`. Wired lexical coverage + verifier fixture checks into CI.
- **Cross-platform CI fixes (`52495314716`), runner timeout fix & live OpenCode execution pilot (`17fab9c`):**
  - Fixed Windows `ZoneInfoNotFoundError` (no bundled `tzdata`) by handling `UTC` natively via `timezone.utc` in `verify_temporal_rules.py`, switching `temporal-jan31-dst-gap` task fixture to `UTC` (keeping real `America/New_York` DST checks guarded in `tests/test_wave2_p2.py`).
  - Fixed macOS CI `30s` verifier timeout on `diff-fuzz-varint-boundary` (`timeout_s: 90`, `--max-iter 20` — seed #7 still hits the 128-byte boundary).
  - Fixed `evals/runners/run_ablation.py` executor timeout bug (added `--exec-timeout` default `180s`, graceful `TimeoutExpired` handling, isolated `{skill_dir}` path).
  - Recorded live `opencode v2.6.7` evidence: isolated trigger eval on `isolation-and-interleaving-model-checker` (`P=1.0, R=1.0, forbidden=0`, `evals/results/trigger-opencode-isolated-isolation.json`) and `n=1` A0-vs-A2 execution pilot on `isolation-oncall-write-skew` (`A0=FAIL 96.1s`, `A2=PASS 80.1s`, `claim_status=DIRECTIONAL_OR_INCONCLUSIVE`, `evals/results/ablation-opencode-isolation.json`).
- **Live Phase 4 smoke & discovery evidence (`8bf6f25`):**
  - Executed `npx -y skills@1.10.1 add . --list -a opencode` locally on macOS (**`Found 68 skills`**).
  - Recorded commit-pinned evidence under `evals/results/`: `harness-opencode.json` (**PASS**, `v2.6.7`, `root-cause-debugger`), `harness-antigravity-cli.json` (**PASS**, `1.6.5`, `root-cause-debugger`), `harness-claude-code.json` (`BLOCKED`, `loggedIn: false`), `harness-codex.json` (`BLOCKED`, `Not logged in`).
- **Full verifier-task coverage (`11 → 21` tasks) & opt-in AST mutant smoke:**
  - Added 10 deterministic verifier-backed tasks under `evals/tasks/` so **all 18/18 innovation skills** (+ 3 core skills) have broken-fail / golden-pass verification fixtures.
  - Added opt-in `--mutant-smoke` (`--src`, `--allow-exec`, isolated temp copy) to `skills/engineering/behavioral-test-and-mutation-audit/scripts/audit_tests.py`.
  - Updated `docs/roadmap/README.md` with exact execution status and commit trail (`a4f650b` → `f2c821d`).
- **Repo cleanup, CI matrix check & Wave 2 verifier tasks (`7 → 11` tasks):**
  - Removed 19 untracked `.DS_Store`/`.pyc` files and 4 `__pycache__` directories; added `evals/review*.html` to `.gitignore`.
  - Documented `auditor_modes.targeted_cli` in `catalog.json` (separating repo-safe auto-scan auditors from targeted CLI engines).
  - Wired `scripts/render_harness_matrix.py --check` into `.github/workflows/validate.yml` and updated `docs/distribution/*` with verified CI green runs `52492430419` (`ccf01da`) and `52493488341` (`bc5554e`).
  - Added 4 deterministic verifier-backed Wave 2 fixture tasks under `evals/tasks/` (`proto-oauth-mixup-xsw`, `lockfree-three-lock-relaxed`, `iam-passrole-chain`, `fin-loan-penny-xirr`).
- **Phase 5 Wave 2 — P2 completion (`#14`–`#18`, `63 → 68` skills, `57 → 62` stdlib helpers; all 18/18 innovation backlog skills shipped):**
  - `skills/engineering/build-hermeticity-and-reproducibility-forensics/` (`scripts/diff_build_artifacts.py` — read-only dir/`.zip`/`.whl`/`.tar*` drift diffing + build config macro/flag checks).
  - `skills/backend/distributed-trace-causal-critical-path/` (`scripts/analyze_otel_traces.py` — backward critical path, interval-union self-time, clock skew, N+1 waterfalls, retry storms).
  - `skills/engineering/legacy-binary-and-abi-compat-audit/` (`scripts/audit_abi_layout.py` — LP64/LLP64 C-struct ABI differ + ELF64/Mach-O/PE header inspector).
  - `skills/engineering/recurrence-calendar-and-temporal-algebra/` (`scripts/verify_temporal_rules.py` — `zoneinfo` DST gap/fold simulation, Jan-31 anchor drift, `[start, end)` intervals).
  - `skills/backend/financial-model-and-amortization-auditor/` (`scripts/audit_financial_math.py` — exact `Decimal` Hamilton penny allocation, amortization reconciliation, `ACT/360`/`ACT/365F`/`30E/360`, XIRR sign-flip warning).
  - Added golden cases `eng-26`–`eng-28`, `backend-12`–`backend-13` (`80 → 85`), 20 trigger cases (`157 → 177`, `68/68` pos & neg), `catalog.json` entries, and `tests/test_wave2_p2.py`.
- **Phase 5 Wave 2 — P1 Batch 2 (`#10`–`#13`, `59 → 63` skills, `53 → 57` stdlib helpers):**
  - `skills/rag/multi-agent-orchestration-and-failure-modes/` (`scripts/audit_agent_graph.py` — unbounded SCC cycles, parallel write races, non-idempotent retried side effects, multiplicative retry/fan-out amplification, timeouts).
  - `skills/backend/sql-planner-dialect-and-cost-forensics/` (`scripts/analyze_explain_plan.py` — PostgreSQL `EXPLAIN (FORMAT JSON)` & SQLite plan forensics, `100x+` misestimates, temp disk spills, exclusive self-time, `Heap Fetches`, ESR order).
  - `skills/security/k8s-rbac-graph-and-cloud-blast-radius/` (`scripts/trace_rbac_escalation.py` — K8s `impersonate`/`bind`/`escalate`/`pods/exec`/secrets escalation & AWS IAM `PassRole` 2-hop, policy mutation, wildcard trust).
  - `skills/security/unicode-bidi-normalization-and-parser-differentials/` (`scripts/audit_unicode_and_json_diffs.py` — Trojan Source bidi controls, zero-width chars, NFKC/casefold collisions, duplicate JSON keys, URL backslash/`@` confusion).
  - Added golden cases `rag-05`, `backend-11`, `sec-12`, `sec-13` (`76 → 80`), 16 trigger cases (`141 → 157`, `63/63` pos & neg), `catalog.json` entries, and `tests/test_wave2_p1_batch2.py`.
- **Phase 5 Wave 2 — P1 Batch 1 (`#6`–`#9`, `55 → 59` skills, `49 → 53` stdlib helpers):**
  - `skills/security/protocol-state-confusion-and-auth-proofs/` (`scripts/check_protocol_trace.py` — RFC 9207 OAuth2 mix-up, PKCE, WebAuthn origin/RP-ID replay, SAML XSW DOM lookup, JWT `jku`/`x5u`/`kid`, signed-vs-parsed field scope).
  - `skills/engineering/lockfree-memory-ordering-and-deadlock-proofs/` (`scripts/check_lock_graph.py` — Tarjan SCC lock cycles, `Relaxed`/`Release`/`Acquire`/`SeqCst` litmus checks, CAS ABA, Go `defer Unlock()` in loops).
  - `skills/engineering/ml-training-dynamics-and-silent-divergence/` (`scripts/audit_training_logs.py` — CSV/JSONL NaN onset, loss spikes, grad-norm saturation, train/val divergence, zero-PyTorch AST loop checks).
  - `skills/engineering/scientific-solver-verification-and-uq/` (`scripts/verify_convergence.py` — Richardson order, GCI, CFL/Fourier stability, ODE stiffness ratio, non-symplectic drift, exact rational SI dimensions).
  - Added golden cases `sec-11`, `eng-23`–`eng-25` (`72 → 76`), 16 trigger cases (`125 → 141`, `59/59` pos & neg), `catalog.json` role-pack entries, and `tests/test_wave2_p1_batch1.py`.
- **Phase 2 completion — Repo-wide pruning, structured evidence, role packs & L1 tightening:**
  - Migrated all **31** remaining skill scripts from `rglob("*")` to standalone pruned `os.walk(..., followlinks=False)` (`0` `rglob(` calls remain under `skills/`).
  - Upgraded `skills/engineering/change-verification-gate/scripts/check_verification_evidence.py` to validate structured JSON verification manifests (`commit`/`snapshot`, optional `--verify-git`, `commands[].exit_code` vs `verdict`, `skipped` count, and `unverified` list).
  - Added [`catalog.json`](catalog.json) defining **7 role packs** (`core`, `systems`, `security`, `ai-evals`, `web-ui`, `sci-comp`, `ops-editorial`) covering all 55 skills with zero orphans.
  - Tightened all 55 L1 `SKILL.md` descriptions from `24,236` → `13,930` chars (**−42.5%**, avg `253.3` chars/skill) while raising zero-token lexical trigger test precision (`0.829` → `0.846`), recall (`0.829` → `0.943`), and accuracy (`0.750` → `0.850`).
- **Phase 4 tooling — Evidence-gated harness matrix:** Added `scripts/render_harness_matrix.py` (`--check` rejects live `activated`/`execution_tested` claims without commit-pinned JSON evidence under `evals/results/harness-*.json`). Live cross-harness/second-model runs remain `BLOCKED`/`UNVERIFIED` pending authenticated CLI runs.
- **Phase 3 Batch 2 — Top-5 specialist skills #3–#5 (`52 → 55` skills, `46 → 49` stdlib helpers):**
  - `skills/security/differential-security-and-supply-chain-forensics/` (`scripts/audit_diff_and_supply_chain.py` — git/dir capability delta, removed auth/guard checks, bounded 3-hop Python AST taint tracing, lockfile registry host/SRI/lifecycle/typosquat forensics).
  - `skills/engineering/binary-protocol-and-pcap-forensics/` (`scripts/inspect_wire_capture.py` — pure-stdlib hex/binary/pcap/pcapng parsing, TCP sequence-gap warnings, length-field inference, entropy scan, 12 CRC-16 + 4 CRC-32 + checksum solver, protobuf unsigned/zigzag varint decoder).
  - `skills/engineering/differential-fuzzing-and-metamorphic-testing/` (`scripts/run_metamorphic_diff.py` — read-only Hypothesis/`fast-check`/`proptest` harness auditor plus opt-in `--allow-exec` isolated differential/metamorphic fuzzing, 3/3 reproducibility checks, and `ddmin` shrinking).
  - Added golden cases `sec-10`, `eng-21`, `eng-22` (`69 → 72`), 12 trigger cases (`113 → 125`, `55/55` positive & negative), 3 verifier-backed fixture tasks (`4 → 7`: `diff-ssrf-lockfile`, `pcap-custom-crc-frame`, `diff-fuzz-varint-boundary`), and `tests/test_phase3_batch2.py`.
- **Phase 3 Batch 1 — Top-5 specialist skills (`50 → 52` skills, `44 → 46` stdlib helpers):**
  - `skills/backend/isolation-and-interleaving-model-checker/` (`scripts/model_check_interleavings.py` — Adya `G0`–`G2` DSG cycle finder, bounded BFS multi-actor interleaving explorer with restricted AST evaluator, PG/MySQL/SQLite WAL anomaly matrix).
  - `skills/rag/eval-statistics-and-bias-calibration/` (`scripts/analyze_eval_runs.py` — standalone paired statistical eval, judge calibration, and leakage engine).
  - Added golden cases `backend-10` and `rag-04` (`67 → 69`), 8 trigger cases, `isolation-oncall-write-skew` task, and `tests/test_phase3_specialists.py` (`142` total tests).
- **Documentation consolidation:** Rewrote `README.md`, updated `AGENTS.md`, `CONTRIBUTING.md`, `evals/README.md`, `docs/distribution/*`, and `docs/architecture/*` to reflect 52 skills / 46 helpers / 171 refs / 69 golden / 113 trigger / 142 tests; archived 12 historical v1.8.0 release snapshots under `docs/archive/v1.8.0/`.
- **Prior v1.8.0 evaluation & distribution wave:** `docs/evaluation/` suite, `cicd-and-container-hardening` AI-agent CI rules, `docs/distribution/` + `scripts/distribution_smoke.py`, `scripts/trigger_eval.py`, `scripts/harness_smoke.py`, and archived `docs/archive/v1.8.0/` release reports.

### Changed
- **Phase 2 — AST/semantic upgrades to existing auditors:** `$ref`/composition/`items`/OpenAPI `parameters` resolution in `diff_wire_contracts.py` (`AUD-03`); AST function-scoped guard checks & tighter `RETRY_WORD_RE` in `audit_resilient.py`; `AnnAssign`, constant-var/positional nonces & reversed JS `===` in `audit_crypto_usage.py`; scoped `float32` variable tracking in `audit_numerical_hazards.py`; billing-context gating for bare `total` arithmetic in `check_money_safety.py`; `CONCURRENTLY`-in-transaction check in `lint_migrations.py`; Python AST transition-dict extraction in `audit_state_machines.py`; pruned `os.walk` across all upgraded scripts (`tests/test_phase2_upgrades.py`).
- **Validator budget & hygiene:** `validate_skills.py` now uses a `150L` advisory target / `250L` hard cap, bans symlinks inside skill packages, checks nested `references/**/*.md` links + backticked paths, performs case-insensitive duplicate checks, and flags bare `python3 scripts/...` calls inside skills.

### Fixed
- **Phase 0 contract & security hotfixes (`a4f650b`):** Fixed `P0`-only exit bug (`AUD-01`) and unified JSON `"count"` envelope across 7 auditors + `eval_retrieval.py`; removed `shell=True` + `list2cmdline` on Windows in `harness_smoke.py`, `trigger_eval.py`, and `distribution_smoke.py` (`AUD-02`); fixed `api-and-schema-evolution/SKILL.md:34` enum-narrowing contradiction (`AUD-04`); added pruned `os.walk`, tighter IaC YAML detection, and per-auditor `--timeout` in `audit_project.py` (`AUD-06`); hardened `harness_smoke.py` JSON tool-event parsing & Windows path normalization (`AUD-10`); fixed frontmatter-scoped version stamping & YAML escaping in `generate_manifests.py` (`AUD-08`); replaced bare `python3 scripts/` across 7 skills (`AUD-09`). Added `tests/test_script_contracts.py` and expanded `tests/test_validate_skills.py`.
- **Independent full-audit fix wave (baseline `e49ae33`):** deterministic trigger-vote tie-breaking in `scripts/trigger_eval.py`; `scripts/harness_smoke.py` text-host detector requires installed skill path; `scripts/validate_skills.py` enforces `Do not use` negative scope; `skill-authoring` gate forbids hand-setting `metadata.version`. Committed as `61008c9`, CI run 48762610795 12/12; live 40-case trigger eval test P=0.889/R=1.0 (`evals/results/trigger-opencode-40.json`). Reports archived under `docs/archive/v1.8.0/`.
- **Harness-smoke billing-block classification:** `scripts/harness_smoke.py` now treats subscription/payment errors (e.g. Droid `402 No active subscription`) as BLOCKED (exit 2), not FAIL, via `is_auth_error()`.
- **Symlink escape in 12 directory-scanning auditors:** dir walks now skip symlinked files (incl. `preflight_probe` repo scan), so audits cannot read outside the target tree.
- **Stripe secret pattern:** `audit_agent_surface.py` now detects `sk_live_…`/`rk_live_…` literals (with regression test asserting findings never echo the secret).
- **DNS-rebinding pinning in `preflight_probe.py`:** HTTP/HTTPS/TLS probes dial the validated IP with the original hostname kept for Host/SNI, closing the resolve→reconnect TOCTOU (regression test + live verification). Windows `cmd.exe` argv quoting fixed in `scripts/distribution_smoke.py` (`list2cmdline`).

## [1.8.0] - 2026-12-11

### Added
- **`skill-authoring` skill (engineering):** this repo's authoring standard as an executable skill — scope/score gate, description rules, budgets, script/test/eval requirements, manifest sync (adapted from Anthropic `skill-creator`, Apache-2.0, and Pocock `write-a-skill`, MIT; see `THIRD_PARTY_NOTICES.md`).
- **Two deterministic auditors for previously prose-only skills:** `resilient-backend-workflows/scripts/audit_resilient.py` (unbounded retries, unguarded publish/consume, fixed-sleep retries; wired into `scripts/audit_project.py`) and `change-verification-gate/scripts/check_verification_evidence.py` (snapshot pin, commands, outcomes, verdict, unverified declaration in verification reports).
- **`scripts/generate_manifests.py`:** regenerates `.claude-plugin/plugin.json`, per-skill `agents/openai.yaml` Codex adapters, and per-skill `metadata.version` from the skills tree; `--check` mode gates CI against manifest drift.
- **Near-miss trigger evals:** `evals/trigger-cases.jsonl` (14 should-not-trigger cases targeting overlap clusters), plus `docs/audit/` (Phase 1 audit, 6 docs) and `docs/architecture/` (next-generation design, 7 docs).

### Changed
- Clarified skill routing, read-only diagnosis, behavioral test evidence, rollback-safe refactor plans, and snapshot-specific readiness verdicts.
- Separated repository checks from live host discovery, activation, and behavior in the installation and evaluation guides.
- **Frontmatter & validator tightening:** `compatibility` moved to the spec's top-level field on all skills; per-skill `metadata.version` is now generated from the catalog version; every skill carries the untrusted-content safety clause; `validate_skills.py` enforces a 100-line `SKILL.md` cap, a 600-char description target, version sync, and the safety clause.
- **Python floor raised to tested reality:** scripts target Python 3.10+ stdlib; CI runs 3.10/3.12/3.13 × Ubuntu/macOS/Windows plus a pinned `npx skills@1.10.1` discovery smoke (50 skills).
- **Shrunk over-budget bodies:** `website-launch-readiness` 156→91 lines and `ui-ux-laws` 127→98 lines by moving domain/component tables into `references/` (content preserved, activation cost halved).
- **Merged overlapping skills (catalog 52→50):** `api-contract-and-security-audit` into `api-and-schema-evolution` (security mode, RFC 9457 asset moved), `cloud-finops-and-cost-guardrails` into `iac-and-kubernetes-hardening` (FinOps cost mode, auditor moved), and `web-motion-engineering` into `interface-craft-and-hig` (compositor/reduced-motion/View Transitions rules moved). Retired skill names were removed from all active surfaces (router, README, evals); they survive only in historical audit/architecture docs and this changelog.


### Fixed
- The project audit reports missing or invalid helper results as incomplete without discarding valid findings from other checks. The paired scorer rejects duplicate IDs, non-boolean outcomes, and mismatched case sets.
- Corrected guidance on stale frontend results and overlapping optimistic writes, migration cutovers, live incident authorization, and viewport overflow measurement.

## [1.7.0] - 2026-12-03

### Changed
- **Repository Hygiene & Test Module Organization (`tests/`):** Renamed chronological `test_tier*.py` files to domain-meaningful test modules (`test_security_realtime_iac_skills.py`, `test_web_aria_agent_cli_sre_skills.py`, `test_schema_git_dx_profiling_skills.py`, `test_workflow_ratelimit_streaming_skills.py`, `test_parsing_storage_pii_skills.py`, `test_craft_crypto_finops_numerical_skills.py`) and removed macOS `.DS_Store` clutter.
- **2025/2026 Engineering Invariant Upgrades:**
  - `database-and-migration-safety`: added PostgreSQL 18+ `ADD CONSTRAINT ... NOT NULL ... NOT VALID` + `VALIDATE CONSTRAINT` lock-free pattern.
  - `ai-agent-and-llm-security`: added MCP tool & schema poisoning / rug-pull schema-pinning defenses.
  - `auth-session-and-rbac-architect` & `frontend-state-and-data-fetching`: added explicit per-handler AuthZ inside Next.js/React `"use server"` Server Actions and `WCAG 3.3.8` pasteable credential rules.
  - `web-motion-engineering`: linked static CSS motion/reduced-motion scanning in `audit_interface_craft.py`.
- **Documentation & CI Sync:** Updated `SECURITY.md`, `CONTRIBUTING.md`, `AGENTS.md`, `README.md`, and wired full `scripts/audit_project.py . --json` zero-finding self-audit directly into `.github/workflows/validate.yml` (`86` unit checks).

### Fixed
- **Zero-Finding Repo Self-Audit (`audit_project.py .`):** Added `SELF_PATH` skip to `audit_auth.py`, `audit_agent_surface.py`, and `check_money_safety.py`, and replaced dynamic regex compilation inside `audit_finops_iac.py` with static precompiled `HCL_BLOCK_PATTERNS`.

## [1.6.0] - 2026-12-03

### Added
- **4 cross-field master skills synthesized from ecosystem edge cases with Python 3.9+ stdlib auditors** (`48 -> 52` skills, `38 -> 42` scripts):
  - `skills/ui-ux/interface-craft-and-hig/` + `scripts/audit_interface_craft.py` (Apple HIG, Liquid Glass, tactile springs, 44pt targets, surface modes)
  - `skills/security/applied-cryptography-and-key-hygiene/` + `scripts/audit_crypto_usage.py` (AEAD/Argon2id/CSPRNG, constant-time compare, Wycheproof, rotation)
  - `skills/security/cloud-finops-and-cost-guardrails/` + `scripts/audit_finops_iac.py` (Terraform/K8s NAT egress, S3 multipart lifecycle, `gp3`, ASG/HPA caps, `default_tags`)
  - `skills/engineering/numerical-stability-and-scientific-computing/` + `scripts/audit_numerical_hazards.py` (IEEE-754 conditioning, `logsumexp`/`expm1`/`isclose`, float64 reductions, isolated RNGs)
- Expanded `evals/cases.jsonl` (`48 -> 52` cases covering 100% of skills), wired all 4 auditors into `scripts/audit_project.py`, `using-skillbook`, `.claude-plugin/plugin.json` (`1.6.0`), and added `tests/test_tier7_master_skills.py` (`85` total unit checks).

## [1.5.0] - 2026-12-03

### Added
- **3 reliability, client-persistence & privacy skills with Python 3.9+ stdlib auditors** (`45 -> 48` skills, `35 -> 38` scripts):
  - `skills/engineering/regex-safety-and-bounded-parsing/` + `scripts/audit_regex_and_parsing.py`
  - `skills/web/browser-storage-and-offline-sync/` + `scripts/audit_browser_storage.py`
  - `skills/security/synthetic-fixtures-and-pii-scrubbing/` + `scripts/audit_fixtures_and_pii.py`
- Expanded `evals/cases.jsonl` (`45 -> 48` cases covering 100% of skills), wired all 3 auditors into `scripts/audit_project.py`, `using-skillbook`, `.claude-plugin/plugin.json` (`1.5.0`), and added `tests/test_tier6_skills.py` (`79` total unit checks).

### Fixed
- Escaped interpolated pattern capture in `audit_frontend_state.py` via `re.escape(idx_name)`.

## [1.4.0] - 2026-12-03

### Added
- **3 high-ROI workflow & backend-scale skills with Python 3.9+ stdlib auditors** (`42 -> 45` skills, `32 -> 35` scripts):
  - `skills/engineering/state-machines-and-transition-invariants/` + `scripts/audit_state_machines.py`
  - `skills/backend/rate-limiting-and-quota-metering/` + `scripts/audit_rate_limits.py`
  - `skills/backend/streaming-etl-and-memory-bounds/` + `scripts/audit_streaming_io.py`
- Expanded `evals/cases.jsonl` (`42 -> 45` cases), wired all 3 auditors into `scripts/audit_project.py`, `using-skillbook`, `.claude-plugin/plugin.json` (`1.4.0`), and added `tests/test_tier5_roi_skills.py` (`74` total unit checks).

## [1.3.1] - 2026-12-01

### Added
- `scripts/audit_project.py`: Auto-detecting multi-surface umbrella project scanner running applicable skill linters with `--only`, `--skip`, and `--json`.
- `tests/test_router_and_runner.py`: Router/trigger precision checks, comment false-positive tests across 5 regex linters, and `audit_project.py` integration tests (`69` total checks).

### Changed
- Enforced strict 160-line `SKILL.md` budget (`--max-lines`) and explicit `## Limitations` check inside `scripts/validate_skills.py`.
- Standardized `--json` CLI flag on `check_tokens.py` (`32/32` scripts now accept `--json`), `SELF_PATH` skip in `check_craft.py`, and `## Limitations` in `website-launch-readiness`.

## [1.3.0] - 2026-12-01

### Added
- **6 new pure-engineering skills & 6 Python 3.9+ stdlib auditors** (`36 -> 42` skills, `26 -> 32` scripts):
  - `skills/engineering/api-and-schema-evolution/` + `scripts/diff_wire_contracts.py`
  - `skills/engineering/git-archaeology-and-conflict-resolution/` + `scripts/scan_conflict_markers.py`
  - `skills/engineering/env-config-and-monorepo-dx/` + `scripts/check_env_and_cycles.py`
  - `skills/engineering/profiling-and-benchmark-rigor/` + `scripts/compare_benchmarks.py`
  - `skills/engineering/dependency-and-build-hygiene/` + `scripts/audit_manifest_deps.py`
  - `skills/engineering/technical-review-and-adr-craft/` + `scripts/audit_adrs.py`
- Expanded `evals/cases.jsonl` (`36 -> 42` cases covering 100% of skills) and added `tests/test_tier4_skills.py` (`65` total tests).

### Changed
- Updated `using-skillbook`, `references/skill-routing-map.md`, `.claude-plugin/plugin.json` (`1.3.0`), and `README.md` (`42` skills, `32` stdlib linters).

## [1.2.0] - 2026-12-01

### Added
- **6 new cross-domain skills & 6 Python 3.9+ stdlib auditors** (`30 -> 36` skills, `20 -> 26` scripts):
  - `skills/web/frontend-state-and-data-fetching/` + `scripts/audit_frontend_state.py`
  - `skills/web/web-performance-and-cwv/` + `scripts/audit_web_perf.py`
  - `skills/ui-ux/aria-widgets-and-keyboard-a11y/` + `scripts/audit_aria_widgets.py`
  - `skills/rag/agent-context-and-tool-design/` + `scripts/audit_tool_schemas.py`
  - `skills/engineering/cli-and-sdk-ergonomics/` + `scripts/audit_cli_ergonomics.py`
  - `skills/backend/incident-postmortem-and-runbooks/` + `scripts/audit_postmortem.py`
- Expanded `evals/cases.jsonl` (`30 -> 36` cases covering 100% of skills) and added `tests/test_tier3_skills.py` (`57` total tests).

### Changed
- Updated `using-skillbook`, `references/skill-routing-map.md`, `.claude-plugin/plugin.json` (`1.2.0`), and `README.md` (`npx skills update`/`upgrade` commands and 36-skill catalog).

## [1.1.0] - 2026-12-01

### Added
- **7 new cross-domain skills** covering major LLM blind spots (`23 -> 30` skills total):
  - `skills/security/file-uploads-and-storage-safety/` + `scripts/audit_upload_paths.py`
  - `skills/backend/realtime-streaming-and-ws/` + `scripts/audit_realtime.py`
  - `skills/engineering/e2e-and-browser-testing/` + `scripts/audit_e2e.py`
  - `skills/rag/llm-eval-and-structured-outputs/` + `scripts/check_eval_suite.py`
  - `skills/backend/feature-flags-and-experimentation/` + `scripts/check_srm_and_flags.py`
  - `skills/engineering/spec-grilling-and-safe-refactor/`
  - `skills/security/iac-and-kubernetes-hardening/` + `scripts/audit_iac.py`
- **Reproducible Skill Benchmark & Trigger Eval Suite** under `evals/` (`cases.jsonl`, `README.md`, `score_ablation.py`) covering every category (`ui-ux`, `web`, `rag`, `backend`, `security`, `engineering`).
- **Release & OSS hygiene:** Added `SECURITY.md`, `CHANGELOG.md`, and CI status badges in `README.md`.
- **Unit verification:** Added `tests/test_tier2_skills.py` and `tests/test_evals_catalog.py`.

### Changed
- Updated `using-skillbook` routing table and `references/skill-routing-map.md` to cover all 30 skills.
- Updated `.claude-plugin/plugin.json` manifest to `1.1.0` registering all 30 skills.
- Hardened regex matching in `audit_e2e.py`, `audit_realtime.py`, and `check_srm_and_flags.py` against nested parentheses and CamelCase identifiers.

## [1.0.0] - 2026-11-30

### Added
- Initial 23-skill portable `open-skillbook` structure across `ui-ux`, `web`, `rag`, `backend`, `security`, and `engineering`, with 14 Python 3.9+ stdlib scripts, `scripts/validate_skills.py`, `AGENTS.md`, `CONTRIBUTING.md`, `.claude-plugin/plugin.json`, and 3-OS GitHub Actions CI.
