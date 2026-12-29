# Prioritized Skill Catalog — Historical v1.8.0 Target State

> **Historical note:** Superseded by generated [`docs/CATALOG.md`](../CATALOG.md) and [`catalog.json`](../../catalog.json) (68 skills, 7 role packs, 62 stdlib helpers). Retained for Phase 1–2 decision auditability.

Baseline: Phase 1 quality matrix (`docs/audit/SKILL_QUALITY_MATRIX.md`, 52 skills ranked).
This document dispositions **every** existing skill and every proposed addition.
Nothing here creates a skill; construction follows the phases after decisions D1–D10
(`TARGET_ARCHITECTURE.md` §9) are answered. Scores use the model in `SKILL_TAXONOMY.md` §3
(Value/Frequency/Depth/Uniqueness/Measurability, 0–3 each, /15; ≥12 build, 9–11 candidate
with evidence source, ≤8 do not build; **Uniqueness = 0 ⇒ never duplicate a competitor,
whatever the total**).

## 1. Existing catalog disposition (52 = 42 keep + 5 improve + 2 rewrite + 3 merge)

### KEEP — EXCELLENT tier, mechanical standard updates only (8)

`database-and-migration-safety` · `payments-ledger-and-billing-safety` ·
`regex-safety-and-bounded-parsing` · `rag-and-retrieval-architect` ·
`ai-agent-and-llm-security` · `applied-cryptography-and-key-hygiene` ·
`design-tokens-architect` · `frontend-state-and-data-fetching`

### KEEP — GOOD tier, standard updates + routine maintenance (34)

`feature-flags-and-experimentation` · `incident-postmortem-and-runbooks` ·
`observability-and-slo-engineering` · `rate-limiting-and-quota-metering` ·
`realtime-streaming-and-ws` · `streaming-etl-and-memory-bounds` ·
`api-and-schema-evolution` (merge host) · `behavioral-test-and-mutation-audit` ·
`cli-and-sdk-ergonomics` · `data-correctness-and-invariants` ·
`dependency-and-build-hygiene` · `e2e-and-browser-testing` ·
`env-config-and-monorepo-dx` · `git-archaeology-and-conflict-resolution` ·
`numerical-stability-and-scientific-computing` · `performance-and-concurrency-laws` ·
`profiling-and-benchmark-rigor` · `state-machines-and-transition-invariants` ·
`technical-review-and-adr-craft` · `using-skillbook` (table becomes generated) ·
`agent-context-and-tool-design` · `llm-eval-and-structured-outputs` ·
`auth-session-and-rbac-architect` · `cicd-and-container-hardening` ·
`file-uploads-and-storage-safety` · `iac-and-kubernetes-hardening` (merge host) ·
`synthetic-fixtures-and-pii-scrubbing` · `aria-widgets-and-keyboard-a11y` ·
`interface-craft-and-hig` (merge host) · `ux-writing-and-microcopy` ·
`browser-storage-and-offline-sync` · `responsive-and-i18n-layout` ·
`web-data-viz-and-dashboards` · `web-performance-and-cwv`

### IMPROVE — NEEDS_IMPROVEMENT tier, named fix each (5, all P1)

| Skill | Fix | Why |
|---|---|---|
| `resilient-backend-workflows` | Add auditor: idempotency-key/DLQ/backoff/retry-budget presence in queue/outbox code+config | Core claim is checkable; today prose-only |
| `change-verification-gate` | Add evidence checker: staged-snapshot identity + gate-matrix completeness (script) or deepen refs to equivalent manual protocol | Its job *is* evidence-matching |
| `root-cause-debugger` | Deepen refs (~60→120 lines): evidence-trace templates, boundary-instrumentation playbooks; consider trace-format checker | README hero skill, thinnest workflow depth |
| `spec-grilling-and-safe-refactor` | Deepen refs + load-when gates; body stays lean (38L is fine if refs carry protocol) | Thinnest body in catalog |
| `ui-ux-laws` | Shrink body 127L→≤100L (tables→refs, defer to specialists); keep 6-tier hierarchy + tradeoffs | Heaviest generalist activation |

### REWRITE — shape is the defect (2, decision D2)

| Skill | Target shape |
|---|---|
| `website-launch-readiness` | Body → routing + evidence gates (≤100L); 25-domain matrix lives in refs (already does); probe script unchanged. Content preserved, activation weight halved. |
| `zero-slop` | Split by surface: prose rules fold into `ux-writing-and-microcopy`; slim code/comment/commit-craft skill remains. Deprecate only if split rejected. |

### MERGE — content preserved, entry point retired (3, decision D1; one-release aliases)

| Retired entry | Host | Host gains |
|---|---|---|
| `api-contract-and-security-audit` | `api-and-schema-evolution` | Security-audit mode + RFC 9457 asset (host keeps wire-diff script) |
| `cloud-finops-and-cost-guardrails` | `iac-and-kubernetes-hardening` | Cost pass mode (host's IaC auditor + finops checks, one entry) |
| `web-motion-engineering` | `interface-craft-and-hig` | View Transitions + reduced-motion refs |

**Target catalog: 52 − 3 merges = 49**, +1 (`skill-authoring`, below) = **50**.
No DEPRECATE dispositions; removal happens only inside merges with aliases.

## 2. Candidate additions — scored, most rejected on purpose

| Candidate | V/F/D/U/M | Total | Verdict |
|---|---|---|---|
| `skill-authoring` (engineering/meta: this repo's standard, from local `skill-creator` Apache-2.0 + Pocock MIT rules, D8) | 2/2/3/3/2 | **12** | **BUILD (P1)** — only pre-approved-shape addition; teaches the standard end users/maintainers actually need from *this* repo |
| Harness activation-eval runner | 3/1/2/3/3 | 12 | **BUILD AS TOOLING, not a skill** — maintainer infra in `evals/`+`scripts/`; a catalog skill for it would almost never trigger for users |
| Postgres-deep database skill | 3/2/3/1/2 | 11 | Candidate (P2, D4-gated): deepen existing `database-and-migration-safety` refs first; standalone only if evals show the generic skill failing PG tasks |
| Static-analysis/SAST orchestration | 3/1/3/1/2 | 10 | Candidate (P2): reference Trail of Bits by link (CC-BY-SA — no copying); revisit if a license-clean checker emerges |
| React/Next.js best-practices pack | 3/3/2/**0**/2 | 10 | **DO NOT BUILD** — Uniqueness 0 override: Vercel's pack is the standard; link/reference from `frontend-state-and-data-fetching` instead of duplicating |
| Document skills (pdf/docx/pptx/xlsx) | 2/2/2/**0**/2 | 8 | **DO NOT BUILD** — Anthropic's Apache-2.0 set owns this; out of this repo's engineering-judgment niche |
| `mcp-server-builder` | 2/1/2/**0**/1 | 6 | **DO NOT BUILD** — covered upstream and in the local catalog; `agent-context-and-tool-design` already teaches consumption-side design |
| Mobile dev skills (RN/SwiftUI/Kotlin) | 2/1/2/1/1 | 7 | Defer — `interface-craft-and-hig` covers HIG craft; full mobile packs are a D4 scope decision, not a gap to sneak in |
| Release/versioning skill | 1/1/1/1/2 | 6 | **DO NOT BUILD as skill** — solve with manifest generation (§Adapter Strategy); a skill is the wrong form factor |

## 3. Sequencing (mirrors Target Architecture §7)

| Phase | Catalog work | Gate to exit |
|---|---|---|
| A. Freeze & measure | No catalog changes; negative eval cases; live smokes | Evidence table has TESTED rows |
| B. Standardize tooling | Generated manifests; `skills-ref`; version generation; D3/D7/D8 applied | CI drift test green |
| C. Reshape | IMPROVE×5, REWRITE×2, MERGE×3 (49) | Tightened line cap passes; aliases resolve |
| D. Grow with evidence | `skill-authoring` (→50); trigger-eval runner (tooling); PG-deep only on eval evidence | Scores + evals on record per addition |

## 4. What “done” looks like for the catalog

49–50 skills, every one: spec-valid frontmatter with top-level `compatibility`, generated
manifest entries, ≥1 positive + ≥1 near-miss eval case, scripted-or-manual evidence path
stated, limitations honest. Growth beyond 50 requires the §2 score >=12 **and** a two-skill
disambiguation plan for its nearest neighbor — catalog size is a cost (always-loaded L1
tokens), never a goal.
