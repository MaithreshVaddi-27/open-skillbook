# Open Skillbook

[![Validate Skills](https://github.com/MaithreshVaddi-27/open-skillbook/actions/workflows/validate.yml/badge.svg)](https://github.com/MaithreshVaddi-27/open-skillbook/actions/workflows/validate.yml)
[![Agent Skills Spec](https://img.shields.io/badge/Agent_Skills-spec_compliant-2ea44f)](https://agentskills.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Portable, model-agnostic software engineering skills for coding agents. Built on the [Agent Skills specification](https://agentskills.io) and installed anywhere with `npx skills` via [skills.sh](https://skills.sh/).

- **Deterministic Verification Over Vague Checklists:** Paired Python standard-library auditors verify WCAG contrast, SQL migration locks, auth boundaries, SRM chi-square skew, circular imports, benchmark variance, and E2E flakes instead of letting models guess.
- **Compact & Token-Disciplined:** Every `SKILL.md` stays under 160 lines with concrete priority rules, failure tables, and progressive disclosure into `references/` plus structured `audit-template.md` reports.
- **Cross-Platform & Universal:** Zero third-party Python dependencies across macOS, Windows, and Linux; works across Claude Code, Codex, OpenCode, Cursor, Gemini CLI, Windsurf, Copilot, Droid, and any agent supporting `.agents/skills/`.

> [!NOTE]
> GitHub Actions validates every skill spec, benchmark case (`52` skills / `52` golden cases), full umbrella repo self-audit (`scripts/audit_project.py .`), `86` unit checks, and workflow security across Ubuntu, macOS, and Windows.

## Quick Start (`npx skills`)

Requires Node.js (`npx`). Skills live one category level deep under `skills/<category>/<skill-name>/`, so `npx skills` discovers the full catalog automatically without `--full-depth`.

```bash
# Preview all skills before installing
npx skills add MaithreshVaddi-27/open-skillbook --list

# Install interactively (pick skills, agents, and project vs. global scope)
npx skills add MaithreshVaddi-27/open-skillbook

# Install everything globally across detected agents
npx skills add MaithreshVaddi-27/open-skillbook --all -g
```

### Update, Upgrade & Manage

`npx skills update` (alias `upgrade`) updates skills you already installed; to pull **brand-new skills added in newer releases** (such as the new skills in `v1.6.0`), re-run `add` with `--skill '*'` or pick them interactively:

```bash
# Upgrade previously installed skills (project or global)
npx skills update -p -y
npx skills update -g -y
npx skills upgrade -g -y              # `upgrade` is an alias for `update`

# Upgrade one specific skill
npx skills update ui-ux-laws

# Add any new skills released since your last install (e.g. v1.0.0 -> v1.6.0)
npx skills add MaithreshVaddi-27/open-skillbook -g -y --skill '*'

# Inspect or remove installed skills
npx skills list -g
npx skills remove <skill-name>
```

### Role Presets (`--skill`)

```bash
# Frontend, accessibility, design systems & web launch
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill ui-ux-laws --skill interface-craft-and-hig --skill aria-widgets-and-keyboard-a11y \
  --skill design-tokens-architect --skill ux-writing-and-microcopy \
  --skill frontend-state-and-data-fetching --skill browser-storage-and-offline-sync --skill web-performance-and-cwv \
  --skill responsive-and-i18n-layout --skill e2e-and-browser-testing --skill website-launch-readiness

# RAG, AI agents, evals & backend services
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill rag-and-retrieval-architect --skill llm-eval-and-structured-outputs \
  --skill agent-context-and-tool-design --skill ai-agent-and-llm-security \
  --skill database-and-migration-safety --skill resilient-backend-workflows \
  --skill state-machines-and-transition-invariants --skill rate-limiting-and-quota-metering \
  --skill streaming-etl-and-memory-bounds --skill realtime-streaming-and-ws \
  --skill feature-flags-and-experimentation --skill observability-and-slo-engineering \
  --skill incident-postmortem-and-runbooks

# Security, IaC, contracts, builds, CLI & QA
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill spec-grilling-and-safe-refactor --skill technical-review-and-adr-craft \
  --skill api-contract-and-security-audit --skill api-and-schema-evolution \
  --skill auth-session-and-rbac-architect --skill file-uploads-and-storage-safety \
  --skill cicd-and-container-hardening --skill iac-and-kubernetes-hardening \
  --skill applied-cryptography-and-key-hygiene --skill cloud-finops-and-cost-guardrails \
  --skill synthetic-fixtures-and-pii-scrubbing --skill regex-safety-and-bounded-parsing \
  --skill numerical-stability-and-scientific-computing \
  --skill env-config-and-monorepo-dx --skill dependency-and-build-hygiene \
  --skill git-archaeology-and-conflict-resolution --skill profiling-and-benchmark-rigor \
  --skill cli-and-sdk-ergonomics --skill root-cause-debugger \
  --skill behavioral-test-and-mutation-audit --skill change-verification-gate
```

## Target Specific Agents

Pass `-a <agent>` when targeting one tool, or omit `-a` to use the interactive picker:

```bash
npx skills add MaithreshVaddi-27/open-skillbook -a claude-code
npx skills add MaithreshVaddi-27/open-skillbook -a opencode -g
```

| Agent | CLI Flag (`-a`) | Project Path | Global Path (macOS / Linux) | Global Path (Windows) |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `claude-code` | `.claude/skills/` | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
| **OpenCode** | `opencode` | `.opencode/skills/` | `~/.config/opencode/skills/` | `%USERPROFILE%\.config\opencode\skills\` |
| **Cursor** | `cursor` | `.cursor/skills/` *(or `.agents/skills/`)* | `~/.cursor/skills/` | `%USERPROFILE%\.cursor\skills\` |
| **Codex** | `codex` | `.agents/skills/` *(or `.codex/skills/`)* | `~/.codex/skills/` | `%USERPROFILE%\.codex\skills\` |
| **Gemini CLI** | `gemini-cli` | `.gemini/skills/` *(or `.agents/skills/`)* | `~/.gemini/skills/` | `%USERPROFILE%\.gemini\skills\` |
| **Droid (Factory)** | `droid` | `.agents/skills/` | `~/.factory/skills/` | `%USERPROFILE%\.factory\skills\` |
| **Antigravity CLI** | `antigravity` | `.agents/skills/` | `~/.gemini/antigravity-cli/skills/` | `%USERPROFILE%\.gemini\antigravity-cli\skills\` |
| **Other Agents** *(Copilot, Windsurf, Cline, etc.)* | `--all` *(or omit `-a`)* | `.agents/skills/` | Via `npx skills` picker or manual copy | Via `npx skills` picker or manual copy |

Try a single skill without permanent install via `npx skills use MaithreshVaddi-27/open-skillbook@ui-ux-laws`.

<details>
<summary>Alternative installs: Claude Code plugin manifest &amp; offline manual copy</summary>

- **Claude Code plugin manifest:** [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) registers all 52 categorized skill folders for plugin/marketplace discovery while leaving `npx skills` as the default CLI path.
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

## Skill Catalog (52 Skills)

### UI/UX, Accessibility & Design Systems (`skills/ui-ux/`)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [ui-ux-laws](skills/ui-ux/ui-ux-laws/SKILL.md) | 6-tier conflict hierarchy, 20 UX laws, thumb zone, URL state, JIT permissions, WCAG 2.2 AA, dark-pattern bans. | Markdown rules + component matrix + browser/static fallback |
| [aria-widgets-and-keyboard-a11y](skills/ui-ux/aria-widgets-and-keyboard-a11y/SKILL.md) | Native semantics, modal focus traps + `inert` + return focus, WAI-ARIA APG keys, pre-mounted `aria-live` regions. | Stdlib ARIA & focus auditor (`scripts/audit_aria_widgets.py`) |
| [ux-writing-and-microcopy](skills/ui-ux/ux-writing-and-microcopy/SKILL.md) | Action-verb CTAs, What->Why->How error recovery, empty states, stake-matched undo/confirm, ICU i18n safety. | Markdown formulas + anti-confirmshaming rules |
| [design-tokens-architect](skills/ui-ux/design-tokens-architect/SKILL.md) | 3-tier tokens (W3C DTCG 2025.10, OKLCH, CSS vars, Tailwind v4 `@theme`) and dark-mode inversion. | Stdlib contrast & alias checker (`scripts/check_tokens.py`) |
| [interface-craft-and-hig](skills/ui-ux/interface-craft-and-hig/SKILL.md) | Apple HIG (Liquid Glass, 44pt targets, Dynamic Type), pointer-down springs, surface modes, anti-slop craft. | Stdlib HIG & CSS craft auditor (`scripts/audit_interface_craft.py`) |

### Web Architecture, Performance & Launch (`skills/web/`)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [website-launch-readiness](skills/web/website-launch-readiness/SKILL.md) | 25-domain go-live audit covering headers, jurisdiction privacy, SEO, CWV, WCAG 2.2 AA, forms, and DNS/ops. | Stdlib SSRF-safe HTTP/TLS probe (`scripts/preflight_probe.py`) |
| [frontend-state-and-data-fetching](skills/web/frontend-state-and-data-fetching/SKILL.md) | Server vs. client state boundaries, `AbortController` race cancellation, SSR hydration determinism, optimistic rollback. | Stdlib frontend state auditor (`scripts/audit_frontend_state.py`) |
| [browser-storage-and-offline-sync](skills/web/browser-storage-and-offline-sync/SKILL.md) | Safe `localStorage`/`IndexedDB` quotas & corrupt JSON recovery, `onversionchange` upgrades, `Web Locks`, idempotent offline queues. | Stdlib browser storage auditor (`scripts/audit_browser_storage.py`) |
| [web-performance-and-cwv](skills/web/web-performance-and-cwv/SKILL.md) | Core Web Vitals (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`), eager hero priority, font/media geometry, bundle splitting. | Stdlib CWV & bundle auditor (`scripts/audit_web_perf.py`) |
| [responsive-and-i18n-layout](skills/web/responsive-and-i18n-layout/SKILL.md) | Intrinsic Grid/Flexbox, `@container` queries, `dvh`/`svh`, RTL logical properties, WCAG `1.4.10`/`1.4.12` checks. | Stdlib CSS layout linter (`scripts/audit_css_layout.py`) |
| [web-data-viz-and-dashboards](skills/web/web-data-viz-and-dashboards/SKILL.md) | Chart selection, zero-baseline bars, Okabe-Ito colorblind palettes, SVG `<table>` parity, `tabular-nums`, edge states. | Accessible HTML/SVG starters (`assets/`) |
| [web-motion-engineering](skills/web/web-motion-engineering/SKILL.md) | Compositor-only `transform`/`opacity` transitions, View Transitions API, delayed skeletons, reduced motion. | WCAG `2.2.2` / `2.3.1` safeguards |

### RAG, Agents & AI Evals (`skills/rag/`)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [rag-and-retrieval-architect](skills/rag/rag-and-retrieval-architect/SKILL.md) | Structure-aware chunking, hybrid BM25+dense+RRF retrieval, tenant ACL pre-filters, reranking, grounded citations. | Stdlib eval & chunk auditor (`scripts/eval_retrieval.py`) |
| [llm-eval-and-structured-outputs](skills/rag/llm-eval-and-structured-outputs/SKILL.md) | Constrained JSON Schema design, abstention hatches, zero few-shot eval leakage, swap-consistent LLM-as-judge, `pass^k`. | Stdlib JSONL eval suite auditor (`scripts/check_eval_suite.py`) |
| [agent-context-and-tool-design](skills/rag/agent-context-and-tool-design/SKILL.md) | Workflow-consolidated tools, self-correcting error recovery, bounded payloads, observation masking, loss-safe compaction. | Stdlib tool-schema auditor (`scripts/audit_tool_schemas.py`) |

### Backend, Data, Realtime & SRE (`skills/backend/`)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [database-and-migration-safety](skills/backend/database-and-migration-safety/SKILL.md) | `EXPLAIN (ANALYZE, BUFFERS)`, composite/partial indexes, keyset pagination, `SKIP LOCKED`, expand-contract DDL. | Stdlib SQL lock-hazard linter (`scripts/lint_migrations.py`) |
| [resilient-backend-workflows](skills/backend/resilient-backend-workflows/SKILL.md) | Transactional outbox, consumer idempotency, backoff + jitter + DLQs, fencing locks, stampede defense, graceful drain. | Failure decision matrices |
| [rate-limiting-and-quota-metering](skills/backend/rate-limiting-and-quota-metering/SKILL.md) | Sliding-window/token-bucket limiters, spoof-proof proxy IPs, atomic credit reservations, `Retry-After` on `429`. | Stdlib rate-limit auditor (`scripts/audit_rate_limits.py`) |
| [streaming-etl-and-memory-bounds](skills/backend/streaming-etl-and-memory-bounds/SKILL.md) | Constant-memory CSV/NDJSON/export streaming, `stream=True` HTTP caps, chunked upserts, poison-row isolation. | Stdlib streaming I/O auditor (`scripts/audit_streaming_io.py`) |
| [realtime-streaming-and-ws](skills/backend/realtime-streaming-and-ws/SKILL.md) | SSE vs WebSocket selection, WS `Origin` CSWSH checks, session revocation, bounded slow-consumer queues, reconnect jitter. | Stdlib realtime auditor (`scripts/audit_realtime.py`) |
| [feature-flags-and-experimentation](skills/backend/feature-flags-and-experimentation/SKILL.md) | 4-flag separation, fail-safe defaults, SSR hydration snapshot, salted entity hashing, peeking & SRM guards. | Stdlib SRM chi-square & flag auditor (`scripts/check_srm_and_flags.py`) |
| [payments-ledger-and-billing-safety](skills/backend/payments-ledger-and-billing-safety/SKILL.md) | Integer minor-unit/`Decimal` math (`JPY=0`), server pricing, webhook entitlements, out-of-order state guards, ledgers. | Stdlib money-safety checker (`scripts/check_money_safety.py`) |
| [observability-and-slo-engineering](skills/backend/observability-and-slo-engineering/SKILL.md) | OTel trace correlation, secret-free JSON logs, metric cardinality budgets, RED/USE dashboards, SLO burn alerts. | Stdlib telemetry linter (`scripts/check_telemetry.py`) |
| [incident-postmortem-and-runbooks](skills/backend/incident-postmortem-and-runbooks/SKILL.md) | Live SEV outage mitigation/rollback first, executable SRE runbooks, blameless postmortems, guardrail action items. | Stdlib incident/runbook auditor (`scripts/audit_postmortem.py`) |

### Security, AppSec & Cloud Infra (`skills/security/`)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [api-contract-and-security-audit](skills/security/api-contract-and-security-audit/SKILL.md) | REST/GraphQL/webhook contracts, RFC 9457 errors, cursor pagination, idempotency, OWASP API Top 10, HMAC verification. | RFC 9457 Problem Details starter (`assets/`) |
| [auth-session-and-rbac-architect](skills/security/auth-session-and-rbac-architect/SKILL.md) | Session regeneration, hashed refresh-family rotation, OAuth2 `PKCE`+`state`+`nonce`, JWT pinning, tenant RBAC. | Stdlib auth auditor (`scripts/audit_auth.py`) |
| [file-uploads-and-storage-safety](skills/security/file-uploads-and-storage-safety/SKILL.md) | Magic bytes, UUID keys, Zip Slip & decompression-bomb containment, SVG XSS isolation, EXIF strip, presigned bounds. | Stdlib upload & archive auditor (`scripts/audit_upload_paths.py`) |
| [ai-agent-and-llm-security](skills/security/ai-agent-and-llm-security/SKILL.md) | Control/data-plane separation, server tool AuthZ, secret exclusion, DOM/SQL/shell output sinks, runaway loop caps. | Stdlib boundary auditor (`scripts/audit_agent_surface.py`) |
| [cicd-and-container-hardening](skills/security/cicd-and-container-hardening/SKILL.md) | Fork-trigger safety, `env:` script-injection defense, 40-char SHA pinning, OIDC scoping, frozen lockfiles, non-root Dockerfiles. | Stdlib CI/Dockerfile linter (`scripts/audit_pipeline_and_docker.py`) |
| [iac-and-kubernetes-hardening](skills/security/iac-and-kubernetes-hardening/SKILL.md) | Terraform/OpenTofu state secrets & `for_each`, K8s Restricted Pod Security, RBAC, `NetworkPolicy`, Compose port binds. | Stdlib IaC & K8s auditor (`scripts/audit_iac.py`) |
| [synthetic-fixtures-and-pii-scrubbing](skills/security/synthetic-fixtures-and-pii-scrubbing/SKILL.md) | Seeded test factories, RFC 2606 domains, column allowlists, keyed `HMAC-SHA256` anonymization, zero raw dumps. | Stdlib fixture & PII auditor (`scripts/audit_fixtures_and_pii.py`) |
| [applied-cryptography-and-key-hygiene](skills/security/applied-cryptography-and-key-hygiene/SKILL.md) | AEAD encryption (`AES-GCM`/ChaCha20), `Argon2id`, `HKDF`, CSPRNG tokens, timing-safe compares, `key_id` rotation. | Stdlib crypto AST/mode auditor (`scripts/audit_crypto_usage.py`) |
| [cloud-finops-and-cost-guardrails](skills/security/cloud-finops-and-cost-guardrails/SKILL.md) | Pre-deploy Terraform/K8s cost guardrails: NAT VPC endpoints, `gp3`, S3 abort-multipart, log TTL, ASG/HPA caps, `default_tags`. | Stdlib IaC & K8s FinOps auditor (`scripts/audit_finops_iac.py`) |

### Core Engineering (`skills/engineering/`)
| Skill | Scope | Verification & Tooling |
| :--- | :--- | :--- |
| [using-skillbook](skills/engineering/using-skillbook/SKILL.md) | Session router mapping tasks to matching domain skills with evidence-before-done discipline. | Multi-skill composition map |
| [spec-grilling-and-safe-refactor](skills/engineering/spec-grilling-and-safe-refactor/SKILL.md) | One-way-door decision grilling, caller graphs, characterization safety nets, Strangler shadow-read/dual-write cutover, cleanup. | Decision & migration brief template |
| [state-machines-and-transition-invariants](skills/engineering/state-machines-and-transition-invariants/SKILL.md) | Explicit state enums, transition tables, atomic CAS DB updates, lock-free external I/O, dead-end/unreachable graph checks. | Stdlib graph & code auditor (`scripts/audit_state_machines.py`) |
| [regex-safety-and-bounded-parsing](skills/engineering/regex-safety-and-bounded-parsing/SKILL.md) | ReDoS-free regexes, escaped dynamic queries, safe YAML/XML deserialization, nesting depth and payload byte caps. | Stdlib regex & parser auditor (`scripts/audit_regex_and_parsing.py`) |
| [numerical-stability-and-scientific-computing](skills/engineering/numerical-stability-and-scientific-computing/SKILL.md) | IEEE-754 conditioning (`logsumexp`/`expm1`/`isclose`), `float64` reductions, isolated PRNGs, explicit physical unit bounds. | Stdlib numerical AST auditor (`scripts/audit_numerical_hazards.py`) |
| [api-and-schema-evolution](skills/engineering/api-and-schema-evolution/SKILL.md) | Additive wire evolution, request/response variance, Protobuf tag reservation, 3-deploy expand-contract rollouts. | Stdlib OpenAPI/JSON Schema diff (`scripts/diff_wire_contracts.py`) |
| [git-archaeology-and-conflict-resolution](skills/engineering/git-archaeology-and-conflict-resolution/SKILL.md) | Intent-aware merge/rebase conflict resolution, lockfile regeneration, semantic conflict sweeps, `git bisect` forensics. | Stdlib conflict-marker scanner (`scripts/scan_conflict_markers.py`) |
| [env-config-and-monorepo-dx](skills/engineering/env-config-and-monorepo-dx/SKILL.md) | Fail-fast typed startup config, `.env.example` parity, acyclic module boundaries (DAG), reproducible local scripts. | Stdlib env & AST cycle checker (`scripts/check_env_and_cycles.py`) |
| [dependency-and-build-hygiene](skills/engineering/dependency-and-build-hygiene/SKILL.md) | Isolated major upgrades, frozen lockfiles, stdlib-first threshold, runtime vs. dev dependency boundaries. | Stdlib manifest auditor (`scripts/audit_manifest_deps.py`) |
| [technical-review-and-adr-craft](skills/engineering/technical-review-and-adr-craft/SKILL.md) | Non-sycophantic evidence-based review responses, `Blocking` vs `[nit]` PR triage, concise numbered ADRs. | Stdlib ADR completeness auditor (`scripts/audit_adrs.py`) |
| [profiling-and-benchmark-rigor](skills/engineering/profiling-and-benchmark-rigor/SKILL.md) | Flamegraph-first profiling, warmup & DCE prevention, release builds, tail stats (`p50`/`p95`/`p99`/`IQR`), noise floors. | Stdlib benchmark comparator (`scripts/compare_benchmarks.py`) |
| [change-verification-gate](skills/engineering/change-verification-gate/SKILL.md) | Pre-PR gate with rationalization stop-signs, two-axis diff review, and `PASS \| CONDITIONAL \| FAIL \| BLOCKED` proof. | Diff & risk checklist |
| [root-cause-debugger](skills/engineering/root-cause-debugger/SKILL.md) | Reproduce, instrument boundaries, trace backward, fix once, and prove regression across CI flakes and bugs. | Failure playbooks |
| [behavioral-test-and-mutation-audit](skills/engineering/behavioral-test-and-mutation-audit/SKILL.md) | Mutant-flip coverage, boundary-only mocks, revert-to-verify proofs, algebraic properties, flake removal. | Stdlib AST test-hygiene auditor (`scripts/audit_tests.py`) |
| [e2e-and-browser-testing](skills/engineering/e2e-and-browser-testing/SKILL.md) | Semantic locators, zero sleep/`networkidle` flakes, per-worker isolation, real-stack journeys, failure traces. | Stdlib E2E spec linter (`scripts/audit_e2e.py`) |
| [cli-and-sdk-ergonomics](skills/engineering/cli-and-sdk-ergonomics/SKILL.md) | `stdout`/`stderr` separation, `--json` pipe safety, CI non-TTY prompt guards, `NO_COLOR`, POSIX exit codes. | Stdlib CLI ergonomics auditor (`scripts/audit_cli_ergonomics.py`) |
| [performance-and-concurrency-laws](skills/engineering/performance-and-concurrency-laws/SKILL.md) | Async loop protection, bounded fan-out, shared connection pools, streaming I/O, linear data structures. | Stdlib AST/perf auditor (`scripts/audit_perf_hazards.py`) |
| [data-correctness-and-invariants](skills/engineering/data-correctness-and-invariants/SKILL.md) | UTC past instants vs. `(wall_time, IANA)` schedules, UTF-8/grapheme bounds, `0`/falsy checks, CSV formulas, state machines. | Stdlib data-hazard checker (`scripts/check_data_hazards.py`) |
| [zero-slop](skills/engineering/zero-slop/SKILL.md) | Cuts synthetic AI prose, narrator comments, swallowed errors, template UI clichés, and bloated commits. | Stdlib craft checker (`scripts/check_craft.py`) |

## Repository Structure

```text
open-skillbook/
├── .claude-plugin/plugin.json            # Optional Claude Code plugin manifest
├── .github/workflows/validate.yml        # SHA-pinned 3-OS CI matrix
├── skills/
│   ├── ui-ux/                            # ui-ux-laws, aria-widgets-and-keyboard-a11y, ux-writing-and-microcopy, design-tokens-architect, interface-craft-and-hig
│   ├── web/                              # website-launch-readiness, frontend-state-and-data-fetching, browser-storage-and-offline-sync, web-performance-and-cwv, responsive-and-i18n-layout, web-data-viz-and-dashboards, web-motion-engineering
│   ├── rag/                              # rag-and-retrieval-architect, llm-eval-and-structured-outputs, agent-context-and-tool-design
│   ├── backend/                          # database-and-migration-safety, resilient-backend-workflows, rate-limiting-and-quota-metering, streaming-etl-and-memory-bounds, realtime-streaming-and-ws, feature-flags-and-experimentation, payments-ledger-and-billing-safety, observability-and-slo-engineering, incident-postmortem-and-runbooks
│   ├── security/                         # api-contract-and-security-audit, auth-session-and-rbac-architect, file-uploads-and-storage-safety, ai-agent-and-llm-security, cicd-and-container-hardening, iac-and-kubernetes-hardening, synthetic-fixtures-and-pii-scrubbing, applied-cryptography-and-key-hygiene, cloud-finops-and-cost-guardrails
│   └── engineering/                      # using-skillbook, spec-grilling-and-safe-refactor, state-machines-and-transition-invariants, regex-safety-and-bounded-parsing, numerical-stability-and-scientific-computing, api-and-schema-evolution, git-archaeology-and-conflict-resolution, env-config-and-monorepo-dx, dependency-and-build-hygiene, technical-review-and-adr-craft, profiling-and-benchmark-rigor, change-verification-gate, root-cause-debugger, behavioral-test-and-mutation-audit, e2e-and-browser-testing, cli-and-sdk-ergonomics, performance-and-concurrency-laws, data-correctness-and-invariants, zero-slop
├── evals/                                # 52-case ablation suite (cases.jsonl) + score_ablation.py
├── scripts/
│   ├── validate_skills.py                # Recursive spec, link, duplicate-name, manifest & 160-line validator
│   └── audit_project.py                  # Auto-detecting multi-surface umbrella scanner across all 42 linters
├── tests/                                # Automated domain unit & script tests (86 checks)
├── AGENTS.md
├── CHANGELOG.md
├── CONTRIBUTING.md
└── SECURITY.md
```

## Local Verification & Benchmarks

```bash
# Scan any target repository with matching skill linters automatically
python3 scripts/audit_project.py path/to/project --json

# Validate open-skillbook itself (macOS / Linux)
python3 scripts/validate_skills.py && python3 evals/score_ablation.py && python3 scripts/audit_project.py . && python3 -m unittest discover -s tests -v

# Validate open-skillbook itself (Windows PowerShell)
py -3 scripts/validate_skills.py; if ($?) { py -3 evals/score_ablation.py }; if ($?) { py -3 scripts/audit_project.py . }; if ($?) { py -3 -m unittest discover -s tests -v }
```

All 42 helper scripts under `skills/*/*/scripts/` accept `--json` and use Python 3.9+ standard library only (`python3` on macOS/Linux; `py -3` or `python` on Windows).

- **Changelog & Releases:** See [CHANGELOG.md](CHANGELOG.md) and [GitHub Releases](https://github.com/MaithreshVaddi-27/open-skillbook/releases) (`v1.7.0`).
- **Model Ablation Evals:** See [evals/README.md](evals/README.md) to benchmark any LLM with vs. without skills across the 52-case suite.
- **Security & Contributing:** See [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md), and [MIT License](LICENSE).
