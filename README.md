# Open Skillbook

[![Validate Skills](https://github.com/MaithreshVaddi-27/open-skillbook/actions/workflows/validate.yml/badge.svg)](https://github.com/MaithreshVaddi-27/open-skillbook/actions/workflows/validate.yml)
[![Agent Skills Spec](https://img.shields.io/badge/Agent_Skills-spec_compliant-2ea44f)](https://agentskills.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Open Skillbook is a portable, model-agnostic catalog of **68 engineering Agent Skills** built on the [Agent Skills specification](https://agentskills.io), backed by **62 standalone Python 3.10+ stdlib verification helpers**, **219 focused reference playbooks**, and an evaluation harness with **85 golden rubrics**, **177 trigger queries (`68/68` positive & negative coverage)**, and **21 deterministic verifier-backed task fixtures**.

Skills define what to inspect, when to stop, and what evidence proves a claim. Static helpers flag specific concrete patterns and enforce invariants; they do not substitute for runtime verification inside a live production system.

> **Start with the job, not the whole catalog:**
> - **Clarify contracts or plan a safe refactor:** [spec-grilling-and-safe-refactor](skills/engineering/spec-grilling-and-safe-refactor/SKILL.md)
> - **Diagnose a failure or flake:** [root-cause-debugger](skills/engineering/root-cause-debugger/SKILL.md)
> - **Prove whether concurrent code preserves an invariant:** [isolation-and-interleaving-model-checker](skills/backend/isolation-and-interleaving-model-checker/SKILL.md)
> - **Test whether assertions catch regressions:** [behavioral-test-and-mutation-audit](skills/engineering/behavioral-test-and-mutation-audit/SKILL.md)
> - **Decide whether an eval delta is signal or noise:** [eval-statistics-and-bias-calibration](skills/rag/eval-statistics-and-bias-calibration/SKILL.md)
> - **Gate a commit or PR before merge:** [change-verification-gate](skills/engineering/change-verification-gate/SKILL.md)

## Quick Start (`npx skills`)

Requires **Node.js ≥ 22.20** (`npx`). Skills live one category level deep under `skills/<category>/<skill-name>/`, so `npx skills` discovers the full catalog automatically without `--full-depth`. For reproducible project installs, commit the generated `skills-lock.json` and restore with `npx skills install`. Review a skill's `scripts/` folder before installing globally with `--all -g`.

```bash
# Preview all 68 skills without modifying anything
npx skills add MaithreshVaddi-27/open-skillbook --list

# Install interactively (pick skills, target agents, and project vs. global scope)
npx skills add MaithreshVaddi-27/open-skillbook

# Install the full catalog globally across detected agents
npx skills add MaithreshVaddi-27/open-skillbook --all -g
```

### Update, Upgrade & Manage

`npx skills update` (alias `upgrade`) refreshes skills already installed; to pull **brand-new skills added in newer releases**, re-run `add` with `--skill '*'` or select them interactively:

```bash
# Update installed skills (project or global)
npx skills update -p -y
npx skills update -g -y
npx skills upgrade -g -y              # alias for `update`

# Update one specific skill
npx skills update isolation-and-interleaving-model-checker

# Adopt newly added skills since your last install
npx skills add MaithreshVaddi-27/open-skillbook -g -y --skill '*'

# Inspect or remove installed skills
npx skills list -g
npx skills remove <skill-name>
```

### Role Presets (`--skill`)

```bash
# Core engineering, debugging, verification & contracts
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill spec-grilling-and-safe-refactor --skill root-cause-debugger \
  --skill behavioral-test-and-mutation-audit --skill differential-fuzzing-and-metamorphic-testing \
  --skill change-verification-gate --skill data-correctness-and-invariants \
  --skill api-and-schema-evolution --skill binary-protocol-and-pcap-forensics \
  --skill state-machines-and-transition-invariants \
  --skill performance-and-concurrency-laws --skill profiling-and-benchmark-rigor \
  --skill env-config-and-monorepo-dx --skill dependency-and-build-hygiene

# Backend, databases, concurrency & reliability
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill database-and-migration-safety --skill isolation-and-interleaving-model-checker \
  --skill resilient-backend-workflows --skill rate-limiting-and-quota-metering --skill streaming-etl-and-memory-bounds \
  --skill realtime-streaming-and-ws --skill payments-ledger-and-billing-safety \
  --skill feature-flags-and-experimentation --skill observability-and-slo-engineering \
  --skill incident-postmortem-and-runbooks

# RAG, AI agents & statistically rigorous evals
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill rag-and-retrieval-architect --skill llm-eval-and-structured-outputs \
  --skill eval-statistics-and-bias-calibration --skill agent-context-and-tool-design --skill ai-agent-and-llm-security

# Security, cryptography, CI/CD & cloud infrastructure
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill auth-session-and-rbac-architect --skill applied-cryptography-and-key-hygiene \
  --skill differential-security-and-supply-chain-forensics \
  --skill file-uploads-and-storage-safety --skill cicd-and-container-hardening --skill iac-and-kubernetes-hardening \
  --skill synthetic-fixtures-and-pii-scrubbing --skill regex-safety-and-bounded-parsing \
  --skill ai-agent-and-llm-security

# Frontend, UI/UX, accessibility & web launch
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill ui-ux-laws --skill interface-craft-and-hig --skill aria-widgets-and-keyboard-a11y \
  --skill design-tokens-architect --skill ux-writing-and-microcopy --skill frontend-state-and-data-fetching \
  --skill browser-storage-and-offline-sync --skill web-performance-and-cwv --skill responsive-and-i18n-layout \
  --skill web-data-viz-and-dashboards --skill e2e-and-browser-testing --skill website-launch-readiness
```

## Target Specific Agents

Pass `-a <agent>` when targeting one host, or omit `-a` for the interactive picker:

```bash
npx skills add MaithreshVaddi-27/open-skillbook -a claude-code
npx skills add MaithreshVaddi-27/open-skillbook -a opencode -g
```

| Agent | CLI Flag (`-a`) | Project Path | Global Path (macOS / Linux) | Global Path (Windows) | Live Activation Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **OpenCode** | `opencode` | `.opencode/skills/` *(native)*, `.agents/skills/` *(compat)* | `~/.config/opencode/skills/` *(native)*, `~/.agents/skills/` *(compat)* | `%USERPROFILE%\.config\opencode\skills\`, `%USERPROFILE%\.agents\skills\` | **PASS** (project scope, `skill` tool event, 1 skill smoked) |
| **Antigravity CLI** | `antigravity-cli` | `.agents/skills/` | Conflict — see [matrix](docs/distribution/HARNESS_SUPPORT_MATRIX.md) (`R4`) | `%USERPROFILE%\.gemini\antigravity-cli\skills\` *(vendor doc)* | **PASS** (project scope, path ref; global unresolved) |
| **Claude Code** | `claude-code` | `.claude/skills/` | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` | **BLOCKED** (logged out in audit env) |
| **Droid (Factory)** | `droid` | `.factory/skills/` *(native)*, `.agents/skills/` *(compat)* | `~/.factory/skills/` *(native)*, `~/.agents/skills/` *(compat)* | `%USERPROFILE%\.factory\skills\`, `%USERPROFILE%\.agents\skills\` | **BLOCKED** (402 subscription required in audit env) |
| **Codex CLI** | `codex` | `.agents/skills/` | `~/.agents/skills/` | `%USERPROFILE%\.agents\skills\` | **UNVERIFIED** (CLI absent; `agents/openai.yaml` generated) |
| **Cursor** | `cursor` | `.agents/skills/` | `~/.cursor/skills/` | `%USERPROFILE%\.cursor\skills\` | **UNVERIFIED** (CLI absent) |
| **Gemini CLI** | `gemini-cli` | `.gemini/skills/` or `.agents/skills/` | `~/.gemini/skills/` or `~/.agents/skills/` | `%USERPROFILE%\.gemini\skills\` or `%USERPROFILE%\.agents\skills\` | **UNVERIFIED** (CLI absent) |
| **GitHub Copilot** | `github-copilot` | `.agents/skills/` or `.github/skills/` | `~/.copilot/skills/` | `%USERPROFILE%\.copilot\skills\` | **UNVERIFIED** (CLI absent) |
| **Other Agents** | `--all` *(or omit `-a`)* | `.agents/skills/` | Via `npx skills` picker or manual copy | Via `npx skills` picker or manual copy | **UNVERIFIED** |

Installer placement (`npx skills@1.10.1`) is CI-tested on Ubuntu, macOS, and Windows via [`scripts/distribution_smoke.py`](scripts/distribution_smoke.py). **File placement ≠ live activation:** see the [Harness Support Matrix](docs/distribution/HARNESS_SUPPORT_MATRIX.md) for per-harness evidence levels and the [Installation Guide](docs/distribution/INSTALLATION.md) for `--copy` mode, troubleshooting, and offline setups.

**Release status:** Latest release is **[`v1.9.0`](https://github.com/MaithreshVaddi-27/open-skillbook/releases/tag/v1.9.0)** (building on [`v1.8.0`](https://github.com/MaithreshVaddi-27/open-skillbook/releases/tag/v1.8.0)): completes Phase 0 contract hotfixes, Phase 1 evaluation infrastructure, Phase 2 AST/semantic/pruning/role-pack/L1-tightening upgrades, all 18/18 innovation backlog specialist skills (68 total, 62 stdlib helpers), Wave 2 engine security/math/graph fixes, deepened reference playbooks, anti-cheat verifier hardening, parallel `audit_project.py`, generated [`docs/CATALOG.md`](docs/CATALOG.md), optional `uv` [`pyproject.toml`](pyproject.toml), and OpenCode `n=1` pilot (`3535adc`, `DIRECTIONAL_OR_INCONCLUSIVE`). Live activation remains `BLOCKED` on Claude Code/Codex (logged out) and Droid (402), and `UNVERIFIED` on absent CLIs; see [Releases](https://github.com/MaithreshVaddi-27/open-skillbook/releases), [`docs/roadmap/`](docs/roadmap/README.md), [`docs/CATALOG.md`](docs/CATALOG.md), and [`docs/GROWTH_AND_BENCHMARKS.md`](docs/GROWTH_AND_BENCHMARKS.md).

<details>
<summary>Alternative installs: Claude Code plugin manifest &amp; offline manual copy</summary>

- **Claude Code plugin manifest:** [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) registers all 68 categorized skill folders (generated by `scripts/generate_manifests.py`, drift-checked in CI).
- **Offline copy (macOS & Linux):**
  ```bash
  git clone https://github.com/MaithreshVaddi-27/open-skillbook.git
  mkdir -p .agents/skills
  cp -R open-skillbook/skills/*/* .agents/skills/
  ```
- **Offline copy (Windows PowerShell):**
  ```powershell
  git clone https://github.com/MaithreshVaddi-27/open-skillbook.git
  New-Item -ItemType Directory -Force -Path .agents\skills | Out-Null
  Get-ChildItem open-skillbook\skills\*\*\* -Directory | Copy-Item -Destination .agents\skills\ -Recurse -Force
  ```

</details>

## Skill Catalog (68 Skills)

### Backend, Data, Concurrency & SRE (`skills/backend/` — 13)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [database-and-migration-safety](skills/backend/database-and-migration-safety/SKILL.md) | `EXPLAIN (ANALYZE, BUFFERS)`, composite/partial indexes, keyset pagination, `SKIP LOCKED`, expand-contract DDL, `CONCURRENTLY` tx checks. | Stdlib SQL lock-hazard linter (`scripts/lint_migrations.py`) |
| [sql-planner-dialect-and-cost-forensics](skills/backend/sql-planner-dialect-and-cost-forensics/SKILL.md) | PostgreSQL `EXPLAIN JSON` & SQLite plan forensics: `100x+` cardinality misestimates, disk spills, exclusive self-time, `Heap Fetches`, ESR indexes. | Stdlib query-plan analyzer (`scripts/analyze_explain_plan.py`) |
| [isolation-and-interleaving-model-checker](skills/backend/isolation-and-interleaving-model-checker/SKILL.md) | Adya `G0`–`G2` DSG cycle checking, bounded BFS multi-actor interleaving traces, PG/MySQL/SQLite WAL anomaly matrix, fencing tokens. | Stdlib DSG & BFS model checker (`scripts/model_check_interleavings.py`) |
| [resilient-backend-workflows](skills/backend/resilient-backend-workflows/SKILL.md) | Transactional outbox, consumer idempotency, backoff + jitter + DLQs, fencing locks, stampede defense, graceful drain. | Stdlib AST-scoped retry/queue auditor (`scripts/audit_resilient.py`) |
| [rate-limiting-and-quota-metering](skills/backend/rate-limiting-and-quota-metering/SKILL.md) | Sliding-window/token-bucket limiters, spoof-proof proxy IPs, atomic credit reservations, `Retry-After` on `429`. | Stdlib rate-limit auditor (`scripts/audit_rate_limits.py`) |
| [streaming-etl-and-memory-bounds](skills/backend/streaming-etl-and-memory-bounds/SKILL.md) | Constant-memory CSV/NDJSON/export streaming, `stream=True` HTTP caps, chunked upserts, poison-row isolation. | Stdlib streaming I/O auditor (`scripts/audit_streaming_io.py`) |
| [realtime-streaming-and-ws](skills/backend/realtime-streaming-and-ws/SKILL.md) | SSE vs WebSocket selection, WS `Origin` CSWSH checks, session revocation, bounded slow-consumer queues, reconnect jitter. | Stdlib realtime auditor (`scripts/audit_realtime.py`) |
| [feature-flags-and-experimentation](skills/backend/feature-flags-and-experimentation/SKILL.md) | 4-flag separation, fail-safe defaults, SSR hydration snapshot, salted entity hashing, peeking & SRM guards. | Stdlib SRM chi-square & flag auditor (`scripts/check_srm_and_flags.py`) |
| [payments-ledger-and-billing-safety](skills/backend/payments-ledger-and-billing-safety/SKILL.md) | Integer minor-unit/`Decimal` math (`JPY=0`), server pricing, webhook entitlements, out-of-order state guards, ledgers. | Stdlib money-safety checker (`scripts/check_money_safety.py`) |
| [financial-model-and-amortization-auditor](skills/backend/financial-model-and-amortization-auditor/SKILL.md) | Exact `Decimal` loan amortization, `ACT/360`/`ACT/365F`/`30E/360` day counts, APR vs APY, Hamilton penny allocation, XIRR sign-flip checks. | Stdlib financial verifier (`scripts/audit_financial_math.py`) |
| [observability-and-slo-engineering](skills/backend/observability-and-slo-engineering/SKILL.md) | OTel trace correlation, secret-free JSON logs, metric cardinality budgets, RED/USE dashboards, SLO burn alerts. | Stdlib telemetry linter (`scripts/check_telemetry.py`) |
| [distributed-trace-causal-critical-path](skills/backend/distributed-trace-causal-critical-path/SKILL.md) | Backward causal critical path on OTel/Jaeger JSON traces, interval-union self-time, clock skew, N+1 waterfalls, retry storms. | Stdlib trace analyzer (`scripts/analyze_otel_traces.py`) |
| [incident-postmortem-and-runbooks](skills/backend/incident-postmortem-and-runbooks/SKILL.md) | Live SEV outage mitigation/rollback first, executable SRE runbooks, blameless postmortems, guardrail action items. | Stdlib incident/runbook auditor (`scripts/audit_postmortem.py`) |

### RAG, Agents & AI Evals (`skills/rag/` — 5)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [rag-and-retrieval-architect](skills/rag/rag-and-retrieval-architect/SKILL.md) | Structure-aware chunking, hybrid BM25+dense+RRF retrieval, tenant ACL pre-filters, reranking, grounded citations. | Stdlib eval & chunk auditor (`scripts/eval_retrieval.py`) |
| [llm-eval-and-structured-outputs](skills/rag/llm-eval-and-structured-outputs/SKILL.md) | Constrained JSON Schema design, abstention hatches, zero few-shot eval leakage, rubric design. | Stdlib JSONL eval suite auditor (`scripts/check_eval_suite.py`) |
| [eval-statistics-and-bias-calibration](skills/rag/eval-statistics-and-bias-calibration/SKILL.md) | Exact binomial McNemar, Wilson 95% CI, task-level cluster bootstrap, `pass@k` vs `pass^k`, κ/PABAK/QWK/α, swap & length bias, n-gram leakage. | Stdlib statistical eval engine (`scripts/analyze_eval_runs.py`) |
| [agent-context-and-tool-design](skills/rag/agent-context-and-tool-design/SKILL.md) | Workflow-consolidated tools, self-correcting error recovery, bounded payloads, observation masking, loss-safe compaction. | Stdlib tool-schema auditor (`scripts/audit_tool_schemas.py`) |
| [multi-agent-orchestration-and-failure-modes](skills/rag/multi-agent-orchestration-and-failure-modes/SKILL.md) | Unbounded orchestration cycles, `3^4=81x` retry amplification, parallel write races, non-idempotent replays, node timeouts. | Stdlib agent-graph auditor (`scripts/audit_agent_graph.py`) |

### Security, AppSec & Cloud Infra (`skills/security/` — 11)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [auth-session-and-rbac-architect](skills/security/auth-session-and-rbac-architect/SKILL.md) | Session regeneration, hashed refresh-family rotation, OAuth2 `PKCE`+`state`+`nonce`, JWT pinning, tenant RBAC. | Stdlib auth auditor (`scripts/audit_auth.py`) |
| [protocol-state-confusion-and-auth-proofs](skills/security/protocol-state-confusion-and-auth-proofs/SKILL.md) | Multi-party OAuth2 AS mix-up (RFC 9207 `iss`), PKCE, WebAuthn origin/RP-ID replay, SAML XSW, JWT `jku`/`kid`, signed-vs-parsed scope. | Stdlib protocol trace & handler auditor (`scripts/check_protocol_trace.py`) |
| [applied-cryptography-and-key-hygiene](skills/security/applied-cryptography-and-key-hygiene/SKILL.md) | AEAD (`AES-GCM`/ChaCha20), `Argon2id`/`scrypt`, `HKDF`, CSPRNG tokens, timing-safe compares, `key_id` rotation. | Stdlib crypto AST/mode auditor (`scripts/audit_crypto_usage.py`) |
| [differential-security-and-supply-chain-forensics](skills/security/differential-security-and-supply-chain-forensics/SKILL.md) | PR capability deltas, removed auth/tenant/SSRF guards, bounded 3-hop Python AST taint traces, lockfile SRI/host swaps, lifecycle hooks, typosquats. | Stdlib differential & lockfile auditor (`scripts/audit_diff_and_supply_chain.py`) |
| [file-uploads-and-storage-safety](skills/security/file-uploads-and-storage-safety/SKILL.md) | Magic bytes, UUID keys, Zip Slip & decompression-bomb containment, SVG XSS isolation, EXIF strip, presigned bounds. | Stdlib upload & archive auditor (`scripts/audit_upload_paths.py`) |
| [ai-agent-and-llm-security](skills/security/ai-agent-and-llm-security/SKILL.md) | Control/data-plane separation, server tool AuthZ, MCP schema pinning, secret exclusion, DOM/SQL/shell output sinks, loop caps. | Stdlib boundary auditor (`scripts/audit_agent_surface.py`) |
| [cicd-and-container-hardening](skills/security/cicd-and-container-hardening/SKILL.md) | Fork-trigger safety, `env:` & AI-action injection defense, 40-char SHA pinning, OIDC scoping, frozen lockfiles, non-root Dockerfiles. | Stdlib CI/Dockerfile linter (`scripts/audit_pipeline_and_docker.py`) |
| [iac-and-kubernetes-hardening](skills/security/iac-and-kubernetes-hardening/SKILL.md) | Terraform/OpenTofu state secrets & `for_each`, K8s Restricted Pod Security, RBAC, `NetworkPolicy`, Compose binds, plus FinOps pass. | Stdlib IaC & FinOps auditors (`scripts/audit_iac.py`, `scripts/audit_finops_iac.py`) |
| [k8s-rbac-graph-and-cloud-blast-radius](skills/security/k8s-rbac-graph-and-cloud-blast-radius/SKILL.md) | Multi-hop K8s RBAC (`impersonate`/`bind`/`escalate`/`pods/exec`) and AWS IAM (`PassRole`+Lambda/EC2, `PutRolePolicy`, wildcard trust) escalation tracing. | Stdlib RBAC/IAM tracer (`scripts/trace_rbac_escalation.py`) |
| [unicode-bidi-normalization-and-parser-differentials](skills/security/unicode-bidi-normalization-and-parser-differentials/SKILL.md) | Trojan Source bidi controls, zero-width chars, NFKC/casefold collisions, duplicate JSON keys, and URL backslash/`@` differentials. | Stdlib Unicode & parser auditor (`scripts/audit_unicode_and_json_diffs.py`) |
| [synthetic-fixtures-and-pii-scrubbing](skills/security/synthetic-fixtures-and-pii-scrubbing/SKILL.md) | Seeded test factories, RFC 2606 domains, column allowlists, keyed `HMAC-SHA256` anonymization, zero raw dumps. | Stdlib fixture & PII auditor (`scripts/audit_fixtures_and_pii.py`) |

### UI/UX, Accessibility & Design Systems (`skills/ui-ux/` — 5)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [ui-ux-laws](skills/ui-ux/ui-ux-laws/SKILL.md) | 6-tier conflict hierarchy, 20 UX laws, thumb zone, URL state, JIT permissions, WCAG 2.2 AA, dark-pattern bans. | Markdown rules + component matrix + browser/static fallback |
| [aria-widgets-and-keyboard-a11y](skills/ui-ux/aria-widgets-and-keyboard-a11y/SKILL.md) | Native semantics, modal focus traps + `inert` + return focus, WAI-ARIA APG keys, pre-mounted `aria-live` regions. | Stdlib ARIA & focus auditor (`scripts/audit_aria_widgets.py`) |
| [ux-writing-and-microcopy](skills/ui-ux/ux-writing-and-microcopy/SKILL.md) | Action-verb CTAs, What->Why->How error recovery, empty states, stake-matched undo/confirm, ICU i18n safety. | Markdown formulas + anti-confirmshaming rules |
| [design-tokens-architect](skills/ui-ux/design-tokens-architect/SKILL.md) | 3-tier tokens (W3C DTCG 2025.10, OKLCH, CSS vars, Tailwind v4 `@theme`) and dark-mode inversion. | Stdlib contrast & alias checker (`scripts/check_tokens.py`) |
| [interface-craft-and-hig](skills/ui-ux/interface-craft-and-hig/SKILL.md) | Apple HIG (Liquid Glass, 44pt targets, Dynamic Type), pointer-down springs, compositor-only web motion + View Transitions. | Stdlib HIG & CSS craft auditor (`scripts/audit_interface_craft.py`) |

### Web Architecture, Performance & Launch (`skills/web/` — 6)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [website-launch-readiness](skills/web/website-launch-readiness/SKILL.md) | 25-domain go-live audit covering headers, jurisdiction privacy, SEO, CWV, WCAG 2.2 AA, forms, and DNS/ops. | Stdlib DNS-pinned SSRF-safe HTTP/TLS probe (`scripts/preflight_probe.py`) |
| [frontend-state-and-data-fetching](skills/web/frontend-state-and-data-fetching/SKILL.md) | Server vs. client state boundaries, `AbortController` race cancellation, SSR hydration determinism, optimistic rollback. | Stdlib frontend state auditor (`scripts/audit_frontend_state.py`) |
| [browser-storage-and-offline-sync](skills/web/browser-storage-and-offline-sync/SKILL.md) | Safe `localStorage`/`IndexedDB` quotas & corrupt JSON recovery, `onversionchange` upgrades, `Web Locks`, idempotent offline queues. | Stdlib browser storage auditor (`scripts/audit_browser_storage.py`) |
| [web-performance-and-cwv](skills/web/web-performance-and-cwv/SKILL.md) | Core Web Vitals (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`), eager hero priority, font/media geometry, bundle splitting. | Stdlib CWV & bundle auditor (`scripts/audit_web_perf.py`) |
| [responsive-and-i18n-layout](skills/web/responsive-and-i18n-layout/SKILL.md) | Intrinsic Grid/Flexbox, `@container` queries, `dvh`/`svh`, RTL logical properties, WCAG `1.4.10`/`1.4.12` checks. | Stdlib CSS layout linter (`scripts/audit_css_layout.py`) |
| [web-data-viz-and-dashboards](skills/web/web-data-viz-and-dashboards/SKILL.md) | Chart selection, zero-baseline bars, Okabe-Ito colorblind palettes, SVG `<table>` parity, `tabular-nums`, edge states. | Accessible HTML/SVG starters (`assets/`) |

### Core Engineering (`skills/engineering/` — 28)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [using-skillbook](skills/engineering/using-skillbook/SKILL.md) | Session router mapping multi-domain tasks to matching skills with evidence-before-done discipline. | Multi-skill composition map |
| [skill-authoring](skills/engineering/skill-authoring/SKILL.md) | Repo authoring standard for creating, rewriting, merging, and reviewing skills: budgets, script/testing rules, eval cases, manifest sync. | Authoring workflow + completion gate |
| [spec-grilling-and-safe-refactor](skills/engineering/spec-grilling-and-safe-refactor/SKILL.md) | One-way-door decision grilling, caller graphs, characterization safety nets, Strangler cutover, cleanup. | Decision & migration brief template |
| [state-machines-and-transition-invariants](skills/engineering/state-machines-and-transition-invariants/SKILL.md) | Explicit state enums, transition tables, atomic CAS DB updates, AST dict graph extraction, dead-end/unreachable checks. | Stdlib graph & AST auditor (`scripts/audit_state_machines.py`) |
| [regex-safety-and-bounded-parsing](skills/engineering/regex-safety-and-bounded-parsing/SKILL.md) | ReDoS-free regexes, escaped dynamic queries, safe YAML/XML deserialization, nesting depth and byte caps. | Stdlib regex & parser auditor (`scripts/audit_regex_and_parsing.py`) |
| [numerical-stability-and-scientific-computing](skills/engineering/numerical-stability-and-scientific-computing/SKILL.md) | IEEE-754 conditioning (`logsumexp`/`expm1`/`isclose`), AST-tracked `float32` reductions, isolated PRNGs, explicit unit bounds. | Stdlib numerical AST auditor (`scripts/audit_numerical_hazards.py`) |
| [scientific-solver-verification-and-uq](skills/engineering/scientific-solver-verification-and-uq/SKILL.md) | Richardson convergence order, GCI, CFL/Fourier stability, ODE stiffness ratio, symplectic drift, exact rational SI dimensions. | Stdlib solver verifier (`scripts/verify_convergence.py`) |
| [ml-training-dynamics-and-silent-divergence](skills/engineering/ml-training-dynamics-and-silent-divergence/SKILL.md) | NaN onset, loss spikes, grad-norm saturation, train/val divergence, missing `zero_grad`, `eval` without `no_grad`, `bf16`/DDP scaling. | Stdlib curve & AST auditor (`scripts/audit_training_logs.py`) |
| [api-and-schema-evolution](skills/engineering/api-and-schema-evolution/SKILL.md) | Additive wire evolution, request/response variance, `$ref`/parameter/composition diffing, Protobuf tags, RFC 9457/OWASP security mode. | Stdlib OpenAPI/JSON Schema diff (`scripts/diff_wire_contracts.py`) |
| [binary-protocol-and-pcap-forensics](skills/engineering/binary-protocol-and-pcap-forensics/SKILL.md) | Unknown binary framing, `.pcap`/`.pcapng` TCP stream reassembly & gap warnings, endianness, CRC-16/32 solver, entropy, zigzag varints. | Stdlib wire & CRC inspector (`scripts/inspect_wire_capture.py`) |
| [legacy-binary-and-abi-compat-audit](skills/engineering/legacy-binary-and-abi-compat-audit/SKILL.md) | C/FFI struct ABI compatibility across LP64 vs LLP64 (`long`=4B Windows trap), offset/padding/size diffs, ELF64/Mach-O/PE headers. | Stdlib ABI & header auditor (`scripts/audit_abi_layout.py`) |
| [recurrence-calendar-and-temporal-algebra](skills/engineering/recurrence-calendar-and-temporal-algebra/SKILL.md) | Jan-31 month-end anchor drift, leap years, `zoneinfo` DST spring-forward gaps/fall-back folds, `[start, end)` interval overlaps. | Stdlib temporal verifier (`scripts/verify_temporal_rules.py`) |
| [differential-fuzzing-and-metamorphic-testing](skills/engineering/differential-fuzzing-and-metamorphic-testing/SKILL.md) | Read-only Hypothesis/`fast-check`/`proptest` harness audit, opt-in isolated differential/metamorphic fuzzing, 3/3 flakiness check, `ddmin` shrinking. | Stdlib harness auditor & fuzzer (`scripts/run_metamorphic_diff.py`) |
| [git-archaeology-and-conflict-resolution](skills/engineering/git-archaeology-and-conflict-resolution/SKILL.md) | Intent-aware merge/rebase conflict resolution, lockfile regeneration, semantic conflict sweeps, `git bisect` forensics. | Stdlib conflict-marker scanner (`scripts/scan_conflict_markers.py`) |
| [env-config-and-monorepo-dx](skills/engineering/env-config-and-monorepo-dx/SKILL.md) | Fail-fast typed startup config, `.env.example` parity, acyclic module boundaries (DAG), reproducible local scripts. | Stdlib env & AST cycle checker (`scripts/check_env_and_cycles.py`) |
| [dependency-and-build-hygiene](skills/engineering/dependency-and-build-hygiene/SKILL.md) | Isolated major upgrades, frozen lockfiles, stdlib-first threshold, runtime vs. dev dependency boundaries. | Stdlib manifest auditor (`scripts/audit_manifest_deps.py`) |
| [build-hermeticity-and-reproducibility-forensics](skills/engineering/build-hermeticity-and-reproducibility-forensics/SKILL.md) | Read-only `.tar`/`.zip`/`.whl`/dir artifact diffs isolating mtime/order/content drift, `SOURCE_DATE_EPOCH`, `-march=native`, `__DATE__`. | Stdlib artifact differ (`scripts/diff_build_artifacts.py`) |
| [technical-review-and-adr-craft](skills/engineering/technical-review-and-adr-craft/SKILL.md) | Non-sycophantic evidence-based review responses, `Blocking` vs `[nit]` PR triage, concise numbered ADRs. | Stdlib ADR completeness auditor (`scripts/audit_adrs.py`) |
| [profiling-and-benchmark-rigor](skills/engineering/profiling-and-benchmark-rigor/SKILL.md) | Flamegraph-first profiling, warmup & DCE prevention, release builds, tail stats (`p50`/`p95`/`p99`/`IQR`), noise floors. | Stdlib benchmark comparator (`scripts/compare_benchmarks.py`) |
| [change-verification-gate](skills/engineering/change-verification-gate/SKILL.md) | Snapshot-matched pre-PR gate with `PASS \| CONDITIONAL \| FAIL \| BLOCKED` verdict semantics. | Stdlib report-evidence checker (`scripts/check_verification_evidence.py`) |
| [root-cause-debugger](skills/engineering/root-cause-debugger/SKILL.md) | Reproduce, instrument boundaries, trace backward, fix once, and prove regression across CI flakes and bugs. | Failure playbooks |
| [behavioral-test-and-mutation-audit](skills/engineering/behavioral-test-and-mutation-audit/SKILL.md) | Mutant-flip coverage, boundary-only mocks, revert-to-verify proofs, algebraic properties, flake removal. | Stdlib AST test-hygiene auditor (`scripts/audit_tests.py`) |
| [e2e-and-browser-testing](skills/engineering/e2e-and-browser-testing/SKILL.md) | Semantic locators, zero sleep/`networkidle` flakes, per-worker isolation, real-stack journeys, failure traces. | Stdlib E2E spec linter (`scripts/audit_e2e.py`) |
| [cli-and-sdk-ergonomics](skills/engineering/cli-and-sdk-ergonomics/SKILL.md) | `stdout`/`stderr` separation, `--json` pipe safety, CI non-TTY prompt guards, `NO_COLOR`, POSIX exit codes. | Stdlib CLI ergonomics auditor (`scripts/audit_cli_ergonomics.py`) |
| [performance-and-concurrency-laws](skills/engineering/performance-and-concurrency-laws/SKILL.md) | Async loop protection, bounded fan-out, shared connection pools, streaming I/O, linear data structures. | Stdlib AST/perf auditor (`scripts/audit_perf_hazards.py`) |
| [lockfree-memory-ordering-and-deadlock-proofs](skills/engineering/lockfree-memory-ordering-and-deadlock-proofs/SKILL.md) | Tarjan SCC deadlock cycles, `Relaxed` publish/consume orderings, store-buffer `SeqCst`, CAS ABA, Go `defer Unlock()` in loops. | Stdlib lock-graph & litmus checker (`scripts/check_lock_graph.py`) |
| [data-correctness-and-invariants](skills/engineering/data-correctness-and-invariants/SKILL.md) | UTC past instants vs. `(wall_time, IANA)` schedules, UTF-8/grapheme bounds, `0`/falsy checks, CSV formulas. | Stdlib data-hazard checker (`scripts/check_data_hazards.py`) |
| [zero-slop](skills/engineering/zero-slop/SKILL.md) | Cuts synthetic AI prose, narrator comments, swallowed errors, template UI clichés, and bloated commits. | Stdlib craft checker (`scripts/check_craft.py`) |

## Repository Structure

```text
open-skillbook/
├── .claude-plugin/plugin.json            # Generated Claude Code plugin manifest
├── .github/workflows/validate.yml        # SHA-pinned 3-OS × 3-Python CI + discovery + fixture gates
├── .skillbook-audit-ignore               # Scoped self-audit exclusions (intentional eval fixture bugs)
├── skills/
│   ├── backend/                          # 13 skills (incl. isolation, sql-planner, trace-path, financial-math)
│   ├── rag/                              # 5 skills (incl. eval-statistics & multi-agent-orchestration)
│   ├── security/                         # 11 skills (incl. diff-security, protocol-confusion, rbac-graph, unicode-diffs)
│   ├── ui-ux/                            # 5 skills
│   ├── web/                              # 6 skills
│   └── engineering/                      # 28 skills (incl. binary-protocol, fuzzing, lockfree, ml, solver, abi, temporal, hermeticity)
├── evals/
│   ├── cases.jsonl                       # 85 golden prompts & rubrics (100% coverage)
│   ├── trigger-cases.jsonl               # 177 trigger queries (68/68 positive & negative coverage)
│   ├── score_ablation.py                 # Catalog schema & paired JSONL scorer
│   ├── runners/                          # analyze_eval_runs.py, run_ablation.py, render_review.py
│   └── tasks/                            # 21 hard verifier-backed fixture tasks (broken fail, golden pass)
├── scripts/
│   ├── _common.py                        # Shared repo-only stdlib helpers (pruned walk, safe_run)
│   ├── validate_skills.py                # Spec, link, symlink, duplicate, and line-budget validator
│   ├── audit_project.py                  # Auto-detecting umbrella scanner (pruned walk, timeouts)
│   ├── generate_manifests.py             # Single-source generator for plugin.json, openai.yaml & versions
│   ├── trigger_eval.py                   # Lexical pre-screen, isolated & batched trigger evaluator
│   ├── render_harness_matrix.py          # Evidence-gated 5-stage harness matrix renderer (--check)
│   ├── harness_smoke.py                  # Headless in-host activation smoke (strict JSON event parsing)
│   └── distribution_smoke.py             # Pinned npx skills install/lock/list/remove smoke
├── catalog.json                          # 7 installable role packs + auto_scan/targeted_cli manifest
├── pyproject.toml                        # Optional zero-runtime-dep config for `uv run` dev workflows
├── docs/
│   ├── CATALOG.md                        # Generated discovery catalog (packs, modes, depth, tasks)
│   ├── GROWTH_AND_BENCHMARKS.md          # Python/uv/Rust assessment, growth plan & future skill gates
│   ├── roadmap/                          # Deep audit, 18-skill backlog, Top-5 designs & Phase 0–5 plan
│   ├── distribution/                     # Installation, harness matrix, cross-platform & update guides
│   ├── architecture/                     # Authoring, portability, taxonomy & provenance standards
│   ├── audit/ & evaluation/              # Baseline Phase 1 audit & v1.8.0 ablation notes
│   └── archive/v1.8.0/                   # Historical point-in-time v1.8.0 release reports
├── tests/                                # 177 unit, contract, portability & specialist tests
├── AGENTS.md
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
└── THIRD_PARTY_NOTICES.md
```

## Local Verification & Evaluation

```bash
# Scan any target repository with matching skill linters automatically
python3 scripts/audit_project.py path/to/project --json

# Full repository gate (macOS / Linux)
python3 scripts/validate_skills.py && \
python3 evals/score_ablation.py && \
python3 scripts/trigger_eval.py --runner lexical --check-coverage && \
python3 evals/runners/run_ablation.py --mode verify-only && \
python3 evals/runners/run_ablation.py --mode reference && \
python3 scripts/generate_manifests.py --check && \
python3 scripts/render_harness_matrix.py --check && \
python3 scripts/audit_project.py . && \
python3 skills/security/cicd-and-container-hardening/scripts/audit_pipeline_and_docker.py . && \
python3 -m unittest discover -s tests -q

# Full repository gate (Windows PowerShell)
py -3 scripts/validate_skills.py; if ($?) { py -3 evals/score_ablation.py }; if ($?) { py -3 scripts/trigger_eval.py --runner lexical --check-coverage }; if ($?) { py -3 evals/runners/run_ablation.py --mode verify-only }; if ($?) { py -3 evals/runners/run_ablation.py --mode reference }; if ($?) { py -3 scripts/generate_manifests.py --check }; if ($?) { py -3 scripts/render_harness_matrix.py --check }; if ($?) { py -3 scripts/audit_project.py . }; if ($?) { py -3 skills/security/cicd-and-container-hardening/scripts/audit_pipeline_and_docker.py . }; if ($?) { py -3 -m unittest discover -s tests -q }
```

Exit codes for `audit_project.py` and registered auditors: `0` clean (no `P0`/`P1` blocking findings), `1` blocking findings detected, `2` incomplete/invalid input or timeout. Static scans never prove runtime behavior.

### Optional `uv` Contributor Workflow

Runtime stays strictly zero-dependency Python 3.10+ stdlib (no `uv` needed to install or run skills). Contributors who prefer [`uv`](https://docs.astral.sh/uv/) can use [`pyproject.toml`](pyproject.toml) for optional dev tools (`pyyaml`, `ruff`):

```bash
uv run python scripts/validate_skills.py
uv run ruff check scripts evals tests
```

## Documentation & Governance

- **Discovery Catalog & Strategy:** [Skill Catalog](docs/CATALOG.md) · [Growth, Benchmarks & Architecture](docs/GROWTH_AND_BENCHMARKS.md)
- **Roadmap & Deep Audit:** [docs/roadmap/README.md](docs/roadmap/README.md)
- **Installation & Harnesses:** [Installation](docs/distribution/INSTALLATION.md) · [Harness Support Matrix](docs/distribution/HARNESS_SUPPORT_MATRIX.md) · [Cross-Platform Guide](docs/distribution/CROSS_PLATFORM_GUIDE.md) · [Update & Maintenance](docs/distribution/UPDATE_AND_MAINTENANCE.md)
- **Standards & Architecture:** [Skill Authoring Standard](docs/architecture/SKILL_AUTHORING_STANDARD.md) · [Portability Standard](docs/architecture/PORTABILITY_STANDARD.md) · [Security & Provenance](docs/architecture/SECURITY_AND_PROVENANCE_POLICY.md)
- **Evaluation:** [evals/README.md](evals/README.md)
- **Project Governance:** [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) · [MIT License](LICENSE)
