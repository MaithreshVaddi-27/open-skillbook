# Open Skillbook

Portable, model-agnostic, and agent-agnostic AI skills built on the open [Agent Skills specification](https://agentskills.io) and structured for direct installation via **[skills.sh](https://skills.sh/)** (`npx skills`).

Tested across **macOS, Windows, and Linux**, and designed for **Claude Code, OpenCode, Codex, Cursor, Gemini CLI, Droid, Antigravity CLI, GitHub Copilot, Windsurf, Cline, Roo Code, and Aider** across **Anthropic, OpenAI, Google, DeepSeek, Qwen, Meta, and Mistral** models.

---

## Quick Install via `skills.sh` (Recommended — macOS, Windows, Linux)

Requires Node.js (`npx`). Works identically in macOS Terminal, Linux shells, and Windows PowerShell / Command Prompt.

```bash
# 1. Preview all available skills without installing
npx skills add MaithreshVaddi-27/open-skillbook --list

# 2. Install interactively (choose skills, target agents, and project vs. global scope)
npx skills add MaithreshVaddi-27/open-skillbook

# 3. Install all skills globally without prompts
npx skills add MaithreshVaddi-27/open-skillbook -g -y

# 4. Install specific skill(s) only
npx skills add MaithreshVaddi-27/open-skillbook --skill website-launch-readiness --skill ui-ux-laws
```

---

## Install for Specific Agents

### Claude Code
```bash
# Project-local (.claude/skills/)
npx skills add MaithreshVaddi-27/open-skillbook -a claude-code

# Global (~/.claude/skills/)
npx skills add MaithreshVaddi-27/open-skillbook -a claude-code -g
```

### OpenCode
```bash
# Project-local (.opencode/skills/)
npx skills add MaithreshVaddi-27/open-skillbook -a opencode

# Global (~/.config/opencode/skills/)
npx skills add MaithreshVaddi-27/open-skillbook -a opencode -g
```

### Other Popular Agents (`npx skills` & Manual Paths)

Use `-a <agent>` with `npx skills add MaithreshVaddi-27/open-skillbook` (run `npx skills add --help` or omit `-a` for the interactive agent selector if your installed `skills` CLI uses a different slug), or copy any folder from `skills/` directly:

| Agent | CLI Target (`-a`) | Project-Local Path | Global Path (macOS / Linux) | Global Path (Windows) |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `claude-code` | `.claude/skills/` | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
| **OpenCode** | `opencode` | `.opencode/skills/` | `~/.config/opencode/skills/` | `%USERPROFILE%\.config\opencode\skills\` |
| **Cursor** | `cursor` | `.cursor/skills/` *(or `.agents/skills/`)* | `~/.cursor/skills/` | `%USERPROFILE%\.cursor\skills\` |
| **Codex** | `codex` | `.agents/skills/` *(or `.codex/skills/`)* | `~/.codex/skills/` | `%USERPROFILE%\.codex\skills\` |
| **Gemini CLI** | `gemini-cli` | `.gemini/skills/` *(or `.agents/skills/`)* | `~/.gemini/skills/` | `%USERPROFILE%\.gemini\skills\` |
| **Droid (Factory)** | `droid` | `.agents/skills/` | `~/.factory/skills/` | `%USERPROFILE%\.factory\skills\` |
| **Antigravity CLI** | `antigravity` | `.agents/skills/` | `~/.gemini/antigravity-cli/skills/` | `%USERPROFILE%\.gemini\antigravity-cli\skills\` |

### Manual Install (No Node.js / Offline)

**macOS & Linux (`bash`/`zsh`):**
```bash
git clone https://github.com/MaithreshVaddi-27/open-skillbook.git
mkdir -p .agents/skills
cp -R open-skillbook/skills/* .agents/skills/
```

**Windows (PowerShell):**
```powershell
git clone https://github.com/MaithreshVaddi-27/open-skillbook.git
New-Item -ItemType Directory -Force -Path .agents\skills | Out-Null
Copy-Item -Recurse -Force open-skillbook\skills\* .agents\skills\
```

*(Swap `.agents/skills` for `.claude/skills` or `.opencode/skills` if targeting a single harness.)*

---

## Skill Catalog

| Skill | Domain | Purpose | Runtime Footprint |
| :--- | :--- | :--- | :--- |
| [website-launch-readiness](skills/website-launch-readiness/SKILL.md) | Web & Production Ops | Evidence-led 25-domain pre-launch audit (security, jurisdiction-aware privacy, SEO/social, Core Web Vitals, WCAG 2.2 AA, forms/anti-abuse, UX, DNS/deployment ops). | Portable Markdown core; optional Python 3.9+ stdlib probe (`scripts/preflight_probe.py`); optional browser/Lighthouse adapters. |
| [ui-ux-laws](skills/ui-ux-laws/SKILL.md) | UI/UX Engineering | Audit, improve, and engineer interfaces using 20 UX laws, Gestalt psychology, Nielsen heuristics, and WCAG 2.2 AA criteria with tradeoff resolution. | Pure portable Markdown + lazy-loaded references; optional browser/DevTools checks. |
| [design-tokens-architect](skills/design-tokens-architect/SKILL.md) | Design Systems | Build and validate 3-tier token systems (W3C DTCG 2025.10, OKLCH, CSS vars, Tailwind v4 `@theme`), light/dark themes, and fluid type/spacing scales. | Portable Markdown core + optional Python 3.9+ stdlib WCAG contrast & alias verifier (`scripts/check_tokens.py`). |
| [ux-writing-and-microcopy](skills/ux-writing-and-microcopy/SKILL.md) | UX Content & i18n | Action-verb CTAs, What->Why->How error recovery, empty states, WCAG `3.3.4` destructive confirmations, and localization-safe parameterized templates. | Pure portable Markdown + lazy-loaded references. |
| [web-data-viz-and-dashboards](skills/web-data-viz-and-dashboards/SKILL.md) | Data Viz & Dashboards | Chart vs. table selection, Okabe-Ito colorblind-safe palettes, SVG `<table>` fallbacks, `tabular-nums`, responsive tables, and edge data states. | Pure portable Markdown + lazy-loaded references. |
| [responsive-and-i18n-layout](skills/responsive-and-i18n-layout/SKILL.md) | Layout & i18n | Intrinsic CSS Grid/Flexbox, `@container` queries, `dvh`/`svh`, RTL logical properties, bidirectional icons, and WCAG `1.4.10` / `1.4.12` resilience. | Portable Markdown core + optional Python 3.9+ stdlib CSS auditor (`scripts/audit_css_layout.py`). |
| [web-motion-engineering](skills/web-motion-engineering/SKILL.md) | Motion & A11y | Compositor-only animations, interruptible transitions, View Transitions API, skeleton timing, and `prefers-reduced-motion` / WCAG `2.2.2` / `2.3.1` compliance. | Pure portable Markdown + lazy-loaded references. |
| [zero-slop](skills/zero-slop/SKILL.md) | Code & Content Quality | Eliminate synthetic AI filler across prose, docs, code, comments, UI tropes, and commits—delivering top-1% human-engineered output while preserving facts and working code. | Portable Markdown core + optional Python 3.9+ stdlib checker (`scripts/check_craft.py`). |
| [api-contract-and-security-audit](skills/api-contract-and-security-audit/SKILL.md) | API & AppSec | REST/GraphQL/webhook contract design, RFC 9457 errors, cursor pagination, idempotency, and OWASP API Top 10 checks (`BOLA`, `SSRF`, HMAC webhooks). | Pure portable Markdown + starter JSON asset (`assets/problem-details.example.json`). |
| [change-verification-gate](skills/change-verification-gate/SKILL.md) | Engineering QA | Strict pre-completion / pre-PR gate verifying diff scope, trust boundaries, silent failures, behavioral tests, and fresh post-edit command proof. | Pure portable Markdown + lazy-loaded references. |
| [root-cause-debugger](skills/root-cause-debugger/SKILL.md) | Debugging & Reliability | Evidence-first Reproduce → Isolate → Trace → Fix Once → Prove Regression debugging workflow across languages and test suites. | Pure portable Markdown + lazy-loaded references. |
| [rag-and-retrieval-architect](skills/rag-and-retrieval-architect/SKILL.md) | RAG & AI Systems | Structure-aware chunking, hybrid BM25+dense+RRF retrieval, tenant ACL pre-filtering, reranking, grounded citations, and offline retrieval evaluation. | Portable Markdown core + optional Python 3.9+ stdlib eval/hygiene checker (`scripts/eval_retrieval.py`). |
| [database-and-migration-safety](skills/database-and-migration-safety/SKILL.md) | Backend & Data Engineering | SQL/ORM indexing, `EXPLAIN (ANALYZE, BUFFERS)` tuning, keyset pagination, atomic concurrency, and expand-contract zero-downtime schema migrations. | Portable Markdown core + optional Python 3.9+ stdlib SQL lock-hazard linter (`scripts/lint_migrations.py`). |
| [ai-agent-and-llm-security](skills/ai-agent-and-llm-security/SKILL.md) | Security & AI AppSec | Prompt/RAG isolation, server-side tool authorization, blast-radius controls, secret hygiene, output-sink sanitization, and runaway loop bounds. | Portable Markdown core + optional Python 3.9+ stdlib boundary auditor (`scripts/audit_agent_surface.py`). |
| [resilient-backend-workflows](skills/resilient-backend-workflows/SKILL.md) | Distributed Backend Systems | Transactional outbox, consumer idempotency, exponential backoff + jitter + DLQs, fencing locks, cache stampede defense, and graceful drain. | Pure portable Markdown + lazy-loaded references. |
| [observability-and-slo-engineering](skills/observability-and-slo-engineering/SKILL.md) | SRE, Reliability & Perf | OpenTelemetry trace correlation, privacy-safe JSON logs, metric cardinality budgets, RED/USE dashboards, and multi-window SLO burn alerts. | Portable Markdown core + optional Python 3.9+ stdlib telemetry linter (`scripts/check_telemetry.py`). |
| [auth-session-and-rbac-architect](skills/auth-session-and-rbac-architect/SKILL.md) | Identity & Access Control | Cookie/JWT hardening, session regeneration, hashed atomic refresh rotation, OAuth2 PKCE + `state`/`nonce`, and tenant-scoped RBAC. | Portable Markdown core + optional Python 3.9+ stdlib auth linter (`scripts/audit_auth.py`). |
| [cicd-and-container-hardening](skills/cicd-and-container-hardening/SKILL.md) | CI/CD & Supply Chain | Safe fork triggers, `env:` script-injection defense, 40-char SHA action pinning, OIDC scoping, frozen lockfiles, and non-root Dockerfiles. | Portable Markdown core + optional Python 3.9+ stdlib pipeline/Docker linter (`scripts/audit_pipeline_and_docker.py`). |
| [payments-ledger-and-billing-safety](skills/payments-ledger-and-billing-safety/SKILL.md) | Billing & FinTech | Minor-unit integer/`Decimal` money math (`JPY=0` safety), server pricing, webhook-verified entitlements, out-of-order state guards, and immutable ledgers. | Portable Markdown core + optional Python 3.9+ stdlib money-safety checker (`scripts/check_money_safety.py`). |
| [behavioral-test-and-mutation-audit](skills/behavioral-test-and-mutation-audit/SKILL.md) | Testing & Verification | Mutant-flip coverage, boundary-only mocks, algebraic properties, and flake elimination (no `sleep()`, fixed ports, or wall-clock drift). | Portable Markdown core + optional Python 3.9+ stdlib test-hygiene auditor (`scripts/audit_tests.py`). |
| [performance-and-concurrency-laws](skills/performance-and-concurrency-laws/SKILL.md) | Systems & Runtime Perf | Event-loop non-blocking rules, bounded async fan-out, shared connection pools, streaming I/O, and `O(n)` data structures. | Portable Markdown core + optional Python 3.9+ stdlib AST/perf auditor (`scripts/audit_perf_hazards.py`). |
| [data-correctness-and-invariants](skills/data-correctness-and-invariants/SKILL.md) | Data Correctness & Edge Cases | UTC past instants vs. `(wall_time, IANA)` schedules, UTF-8/grapheme bounds, `0`/falsy preservation, CSV formula safety, and atomic state transitions. | Portable Markdown core + optional Python 3.9+ stdlib data-hazard scanner (`scripts/check_data_hazards.py`). |

## Cross-OS Notes (macOS, Windows, Linux)

- **Zero external Python packages:** Optional scripts (`preflight_probe.py`, `check_tokens.py`, `audit_css_layout.py`, `check_craft.py`, `eval_retrieval.py`, `lint_migrations.py`, `audit_agent_surface.py`, `check_telemetry.py`, `audit_auth.py`, `audit_pipeline_and_docker.py`, `check_money_safety.py`, `audit_tests.py`, `audit_perf_hazards.py`, `check_data_hazards.py`) use Python 3.9+ standard library only (`python3` on macOS/Linux; `py -3` or `python` on Windows).
- **Consistent line endings:** `.gitattributes` normalizes text files to LF across Windows, macOS, and Linux.
- **3-OS CI verification:** [validate.yml](.github/workflows/validate.yml) runs specification checks and unit tests on `ubuntu-latest`, `macos-latest`, and `windows-latest`.

---

## Repository Layout

```text
open-skillbook/
├── .github/
│   └── workflows/
│       └── validate.yml                  # Ubuntu + macOS + Windows CI matrix
├── skills/                               # Discoverable by skills.sh & Agent Skills loaders
│   ├── ai-agent-and-llm-security/
│   ├── api-contract-and-security-audit/
│   ├── auth-session-and-rbac-architect/
│   ├── behavioral-test-and-mutation-audit/
│   ├── change-verification-gate/
│   ├── cicd-and-container-hardening/
│   ├── data-correctness-and-invariants/
│   ├── database-and-migration-safety/
│   ├── design-tokens-architect/
│   ├── observability-and-slo-engineering/
│   ├── payments-ledger-and-billing-safety/
│   ├── performance-and-concurrency-laws/
│   ├── rag-and-retrieval-architect/
│   ├── resilient-backend-workflows/
│   ├── responsive-and-i18n-layout/
│   ├── root-cause-debugger/
│   ├── ui-ux-laws/
│   ├── ux-writing-and-microcopy/
│   ├── web-data-viz-and-dashboards/
│   ├── web-motion-engineering/
│   ├── website-launch-readiness/
│   └── zero-slop/
├── scripts/
│   └── validate_skills.py                # Agent Skills spec, link & portability linter
├── tests/                                # Automated verification suites
├── .gitattributes
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## Validation & Testing

**macOS & Linux:**
```bash
python3 scripts/validate_skills.py
python3 -m unittest discover -s tests -v
```

**Windows (PowerShell):**
```powershell
py -3 scripts/validate_skills.py
py -3 -m unittest discover -s tests -v
```

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md) for skill authoring standards. Released under the [MIT License](LICENSE).
