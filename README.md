# Open Skillbook

**23 production-grade, agent-agnostic engineering skills** organized by domain (`ui-ux`, `web`, `rag`, `backend`, `security`, `engineering`), built on the [Agent Skills specification](https://agentskills.io), and installed by default via **[skills.sh](https://skills.sh/)** (`npx skills`).

Designed so fast/compact models and frontier models alike enforce real invariants, trade-off hierarchies, and evidence-before-done verification—backed by **14 zero-dependency Python 3.9+ stdlib linters/evaluators** and verified across **macOS, Windows, and Linux**.

---

## Quick Start (`npx skills` Default)

Requires Node.js (`npx`). Works identically in macOS Terminal, Linux shells, and Windows PowerShell / Command Prompt. Because categories sit one level deep under `skills/<category>/<skill-name>/`, `npx skills` discovers all 23 skills automatically:

```bash
# 1. Inspect all 23 skills before installing
npx skills add MaithreshVaddi-27/open-skillbook --list

# 2. Interactive install (pick skills, target agents, and project vs. global scope)
npx skills add MaithreshVaddi-27/open-skillbook

# 3. Install the entire skillbook globally without prompts
npx skills add MaithreshVaddi-27/open-skillbook -g -y
```

### Curated Role Presets (`--skill`)

```bash
# Frontend, Design Systems & Web Launch
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill ui-ux-laws --skill design-tokens-architect \
  --skill ux-writing-and-microcopy --skill responsive-and-i18n-layout --skill website-launch-readiness

# RAG, AI Agents & Backend Engineering
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill rag-and-retrieval-architect --skill ai-agent-and-llm-security \
  --skill database-and-migration-safety --skill resilient-backend-workflows --skill observability-and-slo-engineering

# Security, CI/CD & Core Engineering Discipline
npx skills add MaithreshVaddi-27/open-skillbook \
  --skill using-skillbook --skill api-contract-and-security-audit --skill auth-session-and-rbac-architect \
  --skill cicd-and-container-hardening --skill root-cause-debugger \
  --skill behavioral-test-and-mutation-audit --skill change-verification-gate
```

---

## Install for Specific Agents

Pass `-a <agent>` with `npx skills add MaithreshVaddi-27/open-skillbook` (omit `-a` for the interactive agent selector if your installed `skills` CLI uses a different slug):

```bash
# Claude Code (project or global)
npx skills add MaithreshVaddi-27/open-skillbook -a claude-code
npx skills add MaithreshVaddi-27/open-skillbook -a claude-code -g

# OpenCode (project or global)
npx skills add MaithreshVaddi-27/open-skillbook -a opencode
npx skills add MaithreshVaddi-27/open-skillbook -a opencode -g
```

| Agent | CLI Target (`-a`) | Project-Local Path | Global Path (macOS / Linux) | Global Path (Windows) |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `claude-code` | `.claude/skills/` | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
| **OpenCode** | `opencode` | `.opencode/skills/` | `~/.config/opencode/skills/` | `%USERPROFILE%\.config\opencode\skills\` |
| **Cursor** | `cursor` | `.cursor/skills/` *(or `.agents/skills/`)* | `~/.cursor/skills/` | `%USERPROFILE%\.cursor\skills\` |
| **Codex** | `codex` | `.agents/skills/` *(or `.codex/skills/`)* | `~/.codex/skills/` | `%USERPROFILE%\.codex\skills\` |
| **Gemini CLI** | `gemini-cli` | `.gemini/skills/` *(or `.agents/skills/`)* | `~/.gemini/skills/` | `%USERPROFILE%\.gemini\skills\` |
| **Droid (Factory)** | `droid` | `.agents/skills/` | `~/.factory/skills/` | `%USERPROFILE%\.factory\skills\` |
| **Antigravity CLI** | `antigravity` | `.agents/skills/` | `~/.gemini/antigravity-cli/skills/` | `%USERPROFILE%\.gemini\antigravity-cli\skills\` |

<details>
<summary>Alternative Installs: Optional Claude Plugin Manifest &amp; Offline Manual Copy</summary>

- **Claude Code Plugin Alternative:** An optional `.claude-plugin/plugin.json` manifest is bundled for plugin/marketplace discovery registering all 23 skills across categories.
- **Offline / No-Node Copy (macOS & Linux):**
  ```bash
  git clone https://github.com/MaithreshVaddi-27/open-skillbook.git
  mkdir -p .agents/skills
  cp -R open-skillbook/skills/*/* .agents/skills/
  ```
- **Offline / No-Node Copy (Windows PowerShell):**
  ```powershell
  git clone https://github.com/MaithreshVaddi-27/open-skillbook.git
  New-Item -ItemType Directory -Force -Path .agents\skills | Out-Null
  Get-ChildItem open-skillbook\skills\*\*\* -Directory | Copy-Item -Destination .agents\skills\ -Recurse -Force
  ```

</details>

---

## Skill Catalog (23 Skills Across 6 Domains)

### UI/UX & Design Systems (`skills/ui-ux/`)
| Skill | Purpose | Verification & Tooling |
| :--- | :--- | :--- |
| [ui-ux-laws](skills/ui-ux/ui-ux-laws/SKILL.md) | 6-tier priority hierarchy, 20 UX laws, thumb zone, URL state, JIT permissions, WCAG 2.2 AA, and dark-patterns ban. | Pure Markdown + Component Quick-Reference + browser/static fallback |
| [ux-writing-and-microcopy](skills/ui-ux/ux-writing-and-microcopy/SKILL.md) | Action-verb CTAs, What->Why->How error recovery, empty states, stake-matched undo/confirm, and ICU localization safety. | Pure Markdown + anti-confirmshaming rules |
| [design-tokens-architect](skills/ui-ux/design-tokens-architect/SKILL.md) | 3-tier token systems (W3C DTCG 2025.10, OKLCH, CSS vars, Tailwind v4 `@theme`) and light/dark inversion. | Optional stdlib contrast & alias verifier (`scripts/check_tokens.py`) |

### Web Architecture & Launch (`skills/web/`)
| Skill | Purpose | Verification & Tooling |
| :--- | :--- | :--- |
| [website-launch-readiness](skills/web/website-launch-readiness/SKILL.md) | Evidence-led 25-domain pre-launch audit (security headers, jurisdiction privacy, SEO, CWV, WCAG 2.2 AA, forms, DNS/ops). | Optional stdlib SSRF-safe probe (`scripts/preflight_probe.py`) |
| [responsive-and-i18n-layout](skills/web/responsive-and-i18n-layout/SKILL.md) | Intrinsic Grid/Flexbox, `@container` queries, `dvh`/`svh`, RTL logical properties, and WCAG `1.4.10`/`1.4.12` resilience. | Optional stdlib CSS layout auditor (`scripts/audit_css_layout.py`) |
| [web-data-viz-and-dashboards](skills/web/web-data-viz-and-dashboards/SKILL.md) | Chart vs. table selection, zero-baseline bars, Okabe-Ito palettes, SVG `<table>` parity, `tabular-nums`, and edge states. | Pure Markdown + accessible HTML/SVG starters (`assets/`) |
| [web-motion-engineering](skills/web/web-motion-engineering/SKILL.md) | Compositor-only animations, interruptible transitions, View Transitions API, delayed skeletons, and reduced motion. | Pure Markdown + WCAG `2.2.2` / `2.3.1` safeguards |

### RAG & Search (`skills/rag/`)
| Skill | Purpose | Verification & Tooling |
| :--- | :--- | :--- |
| [rag-and-retrieval-architect](skills/rag/rag-and-retrieval-architect/SKILL.md) | Structure-aware chunking, hybrid BM25+dense+RRF retrieval, tenant ACL pre-filters, reranking, and grounded citations. | Optional stdlib eval & chunk hygiene checker (`scripts/eval_retrieval.py`) |

### Backend, Data & SRE (`skills/backend/`)
| Skill | Purpose | Verification & Tooling |
| :--- | :--- | :--- |
| [database-and-migration-safety](skills/backend/database-and-migration-safety/SKILL.md) | `EXPLAIN (ANALYZE, BUFFERS)`, composite/partial indexes, keyset pagination, `SKIP LOCKED`, and expand-contract DDL. | Optional stdlib SQL lock-hazard linter (`scripts/lint_migrations.py`) |
| [resilient-backend-workflows](skills/backend/resilient-backend-workflows/SKILL.md) | Transactional outbox, consumer idempotency, backoff + full jitter + DLQs, fencing locks, stampede defense, and graceful drain. | Pure Markdown + architecture decision matrices |
| [payments-ledger-and-billing-safety](skills/backend/payments-ledger-and-billing-safety/SKILL.md) | Integer minor-unit/`Decimal` math (`JPY=0`), server-side pricing, webhook entitlements, out-of-order state guards, and ledgers. | Optional stdlib money-safety checker (`scripts/check_money_safety.py`) |
| [observability-and-slo-engineering](skills/backend/observability-and-slo-engineering/SKILL.md) | OTel trace correlation, secret-free JSON logs, metric cardinality budgets, RED/USE dashboards, and SLO burn alerts. | Optional stdlib telemetry linter (`scripts/check_telemetry.py`) |

### Security & AppSec (`skills/security/`)
| Skill | Purpose | Verification & Tooling |
| :--- | :--- | :--- |
| [api-contract-and-security-audit](skills/security/api-contract-and-security-audit/SKILL.md) | REST/GraphQL/webhook contract design, RFC 9457 errors, idempotency, OWASP API Top 10 (`BOLA`, `SSRF`, JWT/CORS), and HMAC webhooks. | Pure Markdown + RFC 9457 JSON starter (`assets/`) |
| [auth-session-and-rbac-architect](skills/security/auth-session-and-rbac-architect/SKILL.md) | Session regeneration, hashed atomic refresh family rotation, OAuth2 `PKCE`+`state`+`nonce`, JWT pinning, and tenant RBAC. | Optional stdlib auth hazard auditor (`scripts/audit_auth.py`) |
| [ai-agent-and-llm-security](skills/security/ai-agent-and-llm-security/SKILL.md) | Control/data-plane separation, server-side tool AuthZ, secret exclusion, DOM/SQL/shell output sinks, and runaway loop bounds. | Optional stdlib boundary auditor (`scripts/audit_agent_surface.py`) |
| [cicd-and-container-hardening](skills/security/cicd-and-container-hardening/SKILL.md) | Fork-trigger safety, `env:` script-injection defense, 40-char SHA pinning, OIDC scoping, frozen lockfiles, and non-root Dockerfiles. | Optional stdlib CI/Dockerfile linter (`scripts/audit_pipeline_and_docker.py`) |

### Core Engineering Discipline (`skills/engineering/`)
| Skill | Purpose | Verification & Tooling |
| :--- | :--- | :--- |
| [using-skillbook](skills/engineering/using-skillbook/SKILL.md) | Bootstrap router mapping tasks to the right domain skill(s) and enforcing evidence-before-done discipline. | Pure Markdown + multi-skill composition map |
| [change-verification-gate](skills/engineering/change-verification-gate/SKILL.md) | Pre-completion / pre-PR gate with rationalization stop-signs, two-axis diff review, and `PASS \| CONDITIONAL \| FAIL \| BLOCKED` proof. | Pure Markdown + risk checklist |
| [root-cause-debugger](skills/engineering/root-cause-debugger/SKILL.md) | Reproduce -> Boundary Instrument -> Trace -> Fix Once -> Prove Regression workflow across languages and CI flakes. | Pure Markdown + failure playbooks |
| [behavioral-test-and-mutation-audit](skills/engineering/behavioral-test-and-mutation-audit/SKILL.md) | Mutant-flip coverage, boundary-only mocks, revert-to-verify proofs, algebraic properties, and flake elimination. | Optional stdlib test-hygiene auditor (`scripts/audit_tests.py`) |
| [performance-and-concurrency-laws](skills/engineering/performance-and-concurrency-laws/SKILL.md) | Event-loop non-blocking laws, bounded async fan-out, shared connection pools, streaming I/O, and linear data structures. | Optional stdlib AST/perf auditor (`scripts/audit_perf_hazards.py`) |
| [data-correctness-and-invariants](skills/engineering/data-correctness-and-invariants/SKILL.md) | UTC past instants vs. `(wall_time, IANA)` schedules, UTF-8/grapheme bounds, `0`/falsy safety, CSV formulas, and state machines. | Optional stdlib data-hazard checker (`scripts/check_data_hazards.py`) |
| [zero-slop](skills/engineering/zero-slop/SKILL.md) | Strip synthetic AI filler across prose, code, comments, UI tropes, and commits into crisp human-engineered output. | Optional stdlib craft checker (`scripts/check_craft.py`) |

---

## Cross-OS Notes & Repository Layout

- **Zero external Python dependencies:** All 14 helper scripts under `skills/*/*/scripts/` use Python 3.9+ stdlib only (`python3` on macOS/Linux; `py -3` or `python` on Windows).
- **3-OS CI & self-linting:** [.github/workflows/validate.yml](.github/workflows/validate.yml) validates every skill, runs all tests, and self-lints repository workflows on `ubuntu-latest`, `macos-latest`, and `windows-latest`.

```text
open-skillbook/
├── .claude-plugin/
│   └── plugin.json                       # Optional Claude Code plugin manifest
├── .github/workflows/
│   └── validate.yml                      # SHA-pinned 3-OS validation & test matrix
├── skills/                               # 1-level category folders (npx skills native)
│   ├── ui-ux/                            # ui-ux-laws, ux-writing-and-microcopy, design-tokens-architect
│   ├── web/                              # website-launch-readiness, responsive-and-i18n-layout, web-data-viz-and-dashboards, web-motion-engineering
│   ├── rag/                              # rag-and-retrieval-architect
│   ├── backend/                          # database-and-migration-safety, resilient-backend-workflows, payments-ledger-and-billing-safety, observability-and-slo-engineering
│   ├── security/                         # api-contract-and-security-audit, auth-session-and-rbac-architect, ai-agent-and-llm-security, cicd-and-container-hardening
│   └── engineering/                      # using-skillbook, change-verification-gate, root-cause-debugger, behavioral-test-and-mutation-audit, performance-and-concurrency-laws, data-correctness-and-invariants, zero-slop
├── scripts/validate_skills.py            # Recursive Agent Skills, link & manifest linter
├── tests/                                # Automated unit & script verification suites
├── .gitattributes
├── AGENTS.md
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Validation & Testing

```bash
# macOS / Linux
python3 scripts/validate_skills.py && python3 -m unittest discover -s tests -v

# Windows (PowerShell)
py -3 scripts/validate_skills.py; if ($?) { py -3 -m unittest discover -s tests -v }
```

Released under the [MIT License](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) for authoring standards.
