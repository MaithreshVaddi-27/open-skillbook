# Skill Taxonomy & Prioritization Model

## 1. Categories (discovery layer — unchanged)

One category level deep under `skills/` (required for `npx skills` discovery):
`ui-ux` (5) · `web` (7) · `rag` (3) · `backend` (9) · `security` (9) · `engineering` (19).
Category = primary discovery home, not a silo: skills routinely compose across categories
(router-owned, see Target Architecture §5).

Boundary repair (documented, no moves proposed): `ui-ux` owns human-interface/device concerns
(laws, widgets, tokens, HIG, microcopy); `web` owns browser-platform architecture
(state, storage, perf, motion, launch). Motion sits on the seam — resolved by the proposed
merge of `web-motion-engineering` into `interface-craft-and-hig` (D1), after which
`ui-ux` = interface craft, `web` = platform behavior, cleanly.

## 2. Facets (classification layer — metadata, not directories)

Every skill is classified in the generated catalog (not hand-edited frontmatter):

| Facet | Values | Why it exists |
|---|---|---|
| Tier | `router` (using-skillbook) · `specialist` (most) · `companion` (checkers/gates: change-verification, behavioral-test) | Composition rules differ by tier; companions verify specialists' output |
| Mode | `decide` · `design` · `audit` · `implement` · `verify` (primary, one) | Prevents audit-vs-implement trigger collisions in overlap clusters |
| Assurance | `scripted` (42 today) · `manual` (10) · `assets` (4 overlap) | Tells users/agents what evidence to expect; drives auditor-missing queue |
| Evidence posture | `read-only` default · `mutating-on-request` (declared) | Security review triage (policy doc) |

Facets are derived at manifest-generation time from a small per-skill classification block
in the catalog source — never a second hand-maintained registry.

## 3. Prioritization score (gate for any new skill or major investment)

Scored 0–3 each (total /15), from Phase 1 evidence + competitor analysis:

| Dimension | 3 = | 0 = |
|---|---|---|
| Practical value | Prevents expensive/unsafe mistakes (data loss, security, wrong merges) | Nicety; agent already fine without it |
| Frequency | Weekly+ for target users | Rare/exotic |
| Depth | Non-obvious expertise a general model reliably gets wrong | Restates training knowledge (spec best-practices cut test) |
| Uniqueness | No quality competitor/local equivalent | Vercel/Anthropic/ECC already covers it well |
| Measurability | Deterministic check or trigger/execution eval exists | Output quality unjudgeable |

**Thresholds:** ≥12 build now · 9–11 candidate, needs a named evidence source first ·
≤8 do not build (reference the competitor instead). Worked examples in
`PRIORITIZED_SKILL_CATALOG.md`. This score is also how roadmap items were sequenced;
it replaces “add skills to increase catalog size” as the growth rule — explicitly rejected.

## 4. Overlap ownership (trigger-collision resolution)

From the Phase 1 audit; each cluster has one **owner** per decision type:

| Cluster | Decide/design | Audit/check | Verify/execute |
|---|---|---|---|
| API contracts | `api-and-schema-evolution` (proposed host) | merged security mode | `diff_wire_contracts.py` |
| IaC | `iac-and-kubernetes-hardening` (proposed host) | merged FinOps cost pass | both auditors, one entry |
| Performance | `performance-and-concurrency-laws` (code) | `profiling-and-benchmark-rigor` (measure) | `web-performance-and-cwv` (browser) |
| Workflow | `spec-grilling-and-safe-refactor` (decide) | `root-cause-debugger` (diagnose) | `behavioral-test…` (test design) → `change-verification-gate` (readiness) |
| UI | `ui-ux-laws` (general audit) | `aria-widgets…` / `responsive…` (specialist) | `interface-craft-and-hig` (Apple craft) |
| Agent/AI | `agent-context-and-tool-design` (design) | `ai-agent-and-llm-security` (security) | `llm-eval-and-structured-outputs` (eval) |

Unmerged clusters are resolved by description `Do not use` boundaries + router, and are
the first targets for trigger-eval near-miss cases (they're where false activations happen).

## 5. Growth rules

- **Freeze default:** no net-new skills until Phase A measurement exists (negative cases +
  ≥2 harness smokes). Merges may reduce 52→49; `skill-authoring` (+1) is the only
  pre-approved-shape addition, pending D4/D8/D9.
- **One-in-one-out above the cap:** beyond 52 entries, an addition must retire/merge another.
- **Competitor-covered ⇒ reference, don't rebuild:** framework rule packs (Vercel), document
  media (Anthropic), deep SAST/fuzz tooling skills (Trail of Bits, CC-BY-SA — link only).
- Every addition ships with its score, eval pair, and catalog sync in one commit
  (Authoring Standard §7). Skills without an evidence source stay candidates, however
  interesting — the spec's “would the agent get this wrong without it?” test is the floor.
