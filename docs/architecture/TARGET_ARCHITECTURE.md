# Open Skillbook — Target Architecture (Next Generation)

> **Status: IMPLEMENTED (v1.8.0, working tree — not yet committed).** Phase 2 design from
> the Phase 1 audit (`docs/audit/`), implemented in the Phase 3 wave: decisions D1–D10
> resolved as the proposed defaults in §9 (merges executed, rewrites shrunk, `skill-authoring`
> added, adapters generated, Python floor 3.10–3.13 in CI). Deferred with cause:
> `skills-ref` CI gate and marketplace/discovery-index schemas (no verified local install;
> see `HARNESS_ADAPTER_STRATEGY.md`). Existing valuable work was preserved throughout.

## 1. Inputs

- Phase 1 audit: `docs/audit/REPOSITORY_AUDIT.md`, `SKILL_QUALITY_MATRIX.md`,
  `HARNESS_COMPATIBILITY.md`, `OS_COMPATIBILITY.md`, `COMPETITOR_ANALYSIS.md`,
  `IMPROVEMENT_ROADMAP.md`.
- Authoritative format: [Agent Skills specification](https://agentskills.io/specification)
  + [best practices](https://agentskills.io/skill-creation/best-practices) +
  [optimizing descriptions](https://agentskills.io/skill-creation/optimizing-descriptions)
  (fetched this phase). Spec essentials unchanged: `name`/`description` required,
  `compatibility` is a **top-level** field (≤500 chars), `allowed-tools` experimental,
  progressive disclosure L1 metadata → L2 body (<500 lines / <5,000 tokens recommended) →
  L3 resources, one-level-deep file references, `skills-ref validate` as reference checker.
- Harness docs fetched this phase: Claude Code skills, OpenCode skills (see
  `HARNESS_ADAPTER_STRATEGY.md` for the extension inventory that shapes the adapter layer).
- Local authoring assets inspected: `skill-creator` (Apache-2.0, bundled
  init/package/validate scripts + detailed guide), `write-a-skill` (MIT, Pocock — description
  discipline + validators), `effective-agent-skills` (rubric). Reuse these; invent nothing.

## 2. Design principles

1. **Portable core, thin adapters.** `SKILL.md` bodies contain only spec-level instructions.
   Harness-specific behavior lives in generated manifest/adapter files, never in core text.
2. **Descriptions are routing contracts.** WHAT + WHEN + `Do not use`, imperative, user-intent
   phrasing, no HOW-summary. Activation is measured, not assumed.
3. **Determinism in code, judgment in prose.** Anything fragile/repetitive becomes a tested
   stdlib script; skills without a script must still name their manual evidence procedure.
4. **Progressive disclosure with budgets.** L1 (description) always loaded but short;
   L2 (`SKILL.md`) loaded on activation and kept lean; L3 (references/assets/scripts) on demand,
   one level deep, loaded via explicit “read X when Y” pointers.
5. **Honest evidence states.** `PASS / FAIL / BLOCKED / MANUAL / UNVERIFIED` is a catalog-wide
   convention, not a per-skill invention. Unrun ≠ passed, everywhere.
6. **Preserve and shrink before growing.** Merges/rewrites of existing skills precede any new
   skill. Catalog growth requires the priority score in `SKILL_TAXONOMY.md` and eval evidence.
7. **Generated manifests, single source of truth.** One catalog source generates every
   distribution manifest; CI fails on drift. Hand-maintained parallel registries are banned.
8. **Security is a catalog property.** Every skill carries the untrusted-content rule, secret
   redaction expectations, and human-confirmation gates for irreversible actions (see policy doc).

## 3. Layered architecture

```text
┌──────────────────────────────────────────────────────────────────────┐
│ L5 DISTRIBUTION  plugin.json · marketplace.json · skills.sh.json     │
│    discovery index · skills-lock guidance · release artifacts        │  generated, CI-diffed
├──────────────────────────────────────────────────────────────────────┤
│ L4 EVALUATION    trigger evals (should/should-not, train/val split)  │
│    execution evals (fixtures, rubrics) · ablation scorer · reports   │  proves L1→L2 quality
├──────────────────────────────────────────────────────────────────────┤
│ L3 VERIFICATION  validate_skills.py · skills-ref · umbrella runner   │
│    unit tests (flag+clean) · installer smoke · portability fixtures  │  proves structure
├──────────────────────────────────────────────────────────────────────┤
│ L2 SKILLS (core, portable)                                           │
│    SKILL.md (≤100 lines target) → references/ · assets/ · scripts/   │
│    49–50 skills after merges; router + specialists + companions      │
├──────────────────────────────────────────────────────────────────────┤
│ L1 ROUTING       using-skillbook (generated table) · role presets    │
│    description contracts · Do-not-use boundaries · overlap owners    │
└──────────────────────────────────────────────────────────────────────┘
        ▲
        │  adapters (thin, generated): Claude plugin/marketplace,
        │  Codex openai.yaml, Vercel discovery, per-host install paths
   PORTABLE CORE — no harness syntax in skill bodies
```

- **L1 Routing** exists because 52 descriptions always-loaded (~6k tokens today) need a
  tested disambiguation owner. Its table becomes **generated** from descriptions (Phase B),
  ending README/router drift.
- **L2 Skills** keep today's one-category-deep layout (`skills/<category>/<skill>/`) —
  required for `npx skills` discovery without `--full-depth` and proven by smoke test.
- **L3 Verification** gains two gates it lacks: official `skills-ref` and an `npx skills`
  discovery smoke asserting the found count equals the catalog count.
- **L4 Evaluation** is the new investment: per-skill trigger sets (positives + near-miss
  negatives), train/validation split per the spec's optimizing-descriptions guide, 3 runs/query,
  trigger-rate ≥0.5 threshold to pass, executed first on flagship/overlap-cluster skills.
  Execution evals reuse existing `evals/cases.jsonl` rubrics with real fixtures for the
  scripted tier. Tooling (a runner script), not a new skill — see catalog doc.
- **L5 Distribution** adds the missing manifests (marketplace, discovery index) by generation.

## 4. Target repository layout

```text
open-skillbook/
├── skills/<category>/<skill>/
│   ├── SKILL.md                 # L2 core: spec frontmatter + lean body
│   ├── references/              # L3-on-demand docs, one level deep, load-when pointers
│   ├── scripts/                 # optional stdlib auditors (--json, manual fallback stated)
│   └── assets/                  # optional templates/starters
├── docs/
│   ├── audit/                   # Phase 1 (existing)
│   ├── architecture/            # this proposal set
│   └── adr/                     # decision records for §9 items as they are answered
├── evals/                       # cases + trigger sets + scorer (L4)
├── scripts/                     # validate_skills.py · audit_project.py · generate_manifests.py (new)
├── tests/                       # structure, script, portability, manifest-sync tests (L3)
├── .claude-plugin/
│   ├── plugin.json              # generated (exists; becomes generated)
│   └── marketplace.json         # generated (new, Codex/ChatGPT consumption)
├── skills.sh.json               # generated discovery config (new)
└── THIRD_PARTY_NOTICES.md       # provenance/attribution (new)
```

No skill directory moves in Phase A–B. Category renames are explicitly out of scope:
`npx skills` discovery, the plugin manifest, and every installed copy depend on current paths.

## 5. Composition model (no excessive context)

- **Default:** 1 primary skill per task. A second skill loads only for a concrete dependency
  the first cannot cover (the `using-skillbook` rule, kept verbatim in spirit).
- **Companion pattern:** specialist + checker (e.g. design skill + its auditor script is
  internal; cross-skill companions are the workflow quartet: spec-grilling → root-cause →
  behavioral-test → change-verification, each owning one decision).
- **Conflict rule:** when descriptions collide, the `Do not use` boundary and the overlap
  owner table in `SKILL_TAXONOMY.md` decide; the router records the choice. No skill may
  instruct loading the whole catalog or a preset bundle by default.
- **Budgets:** L1 description ≤600 chars target (1,024 hard; Claude Code truncates
  description+`when_to_use` listing at 1,536 — irrelevant at our sizes, noted for adapters).
  L2 ≤100 lines / ~1,200 words target (160 hard until shrink wave completes). L3 refs load
  only on their stated trigger conditions.

## 6. Preservation commitments

Existing names/paths/scripts keep working through the migration: merges ship one-release
aliases (old name resolves to host skill in router/README/evals), no script loses its
`--json`/exit-code contract, and every current skill retains its references and assets.
The 8 EXCELLENT and 34 GOOD skills change only where the standard (frontmatter/generator)
requires mechanical updates — content rewrites are reserved for the 2 REWRITE skills.

## 7. Migration phases (exit criteria, not dates)

| Phase | Work | Exit criteria |
|---|---|---|
| **A. Freeze & measure** | Resolve dirty-tree decision (audit D6); P0 docs (Node floor, pinning); negative cases; first live activation smoke (≥2 harnesses) | Clean tree on `main`; evidence table updated with TESTED rows |
| **B. Standardize tooling** | Decide D3/D7; add `generate_manifests.py`, `skills-ref` + installer smoke to CI; Python matrix aligned to claims; `THIRD_PARTY_NOTICES.md` | CI green incl. new gates; manifests provably generated (drift test) |
| **C. Reshape catalog** | Decide D1/D2; execute 3 merges + 2 rewrites; add auditors for `resilient-backend-workflows`/`change-verification-gate`; shrink heavy bodies | Catalog 49–50; validator passes at tightened cap; all tests/evals synced |
| **D. Grow only with evidence** | Decide D4/D5; add `skill-authoring` (P1 candidate); trigger-eval runner for flagship+cluster skills; optional Codex/Vercel adapters | New skills pass score threshold + trigger evals; activation report published per harness |

## 8. Success metrics (reported per release)

- Discovery: `npx skills --list` count == catalog count on CI (3 OS).
- Activation: trigger-eval pass rate per evaluated skill (target ≥0.8 on validation split).
- Verification: 100% scripts flag+clean tested; umbrella findings on self-audit = 0.
- Portability: CI matrix = claimed Python floor…ceiling × 3 OSes, all green.
- Token cost: median L2 words and total L1 catalog chars trended down or flat as catalog grows.

## 9. Unresolved decisions (block implementation, in order)

From Phase 1 audit, carried forward unchanged in substance:

- **D1 Merges:** 3 merges (catalog 52→49) or keep separate entry points?
- **D2 Rewrites:** `zero-slop` split/fold/deprecate? `website-launch-readiness` body shrink?
- **D3 `compatibility`:** spec top-level field (recommended by this design: §Authoring Standard)
  or keep nested `metadata.compatibility`?
- **D4 Scope:** stay generic-engineering, or add framework/vendor/document skills?
- **D5 Harness bar:** which harnesses require live smoke before “supported” (FreeHand path unknown)?
- **D6 Working tree:** commit 35 modified files as-is or revert/rework before Phase A?

New in this phase:

- **D7 Python floor:** test 3.9–3.13 matrix to keep the “3.9+” claim, or raise the documented
  floor to tested versions only (recommended: floor = CI matrix, currently 3.12; widen deliberately).
- **D8 `skill-authoring` sourcing:** adapt Anthropic `skill-creator` (Apache-2.0, retain notices)
  vs write fresh MIT skill informed by Pocock's rules. (Either is acceptable; mixing both
  provenances into one file without notices is not.)
- **D9 Catalog cap:** freeze at ≤52 until L4 activation data exists, or allow growth to ~55
  with the taxonomy score as the gate?
- **D10 Adapter set:** ship Codex marketplace + Vercel discovery adapters in Phase B
  (recommended), or Claude-only until D5 names more required harnesses?
