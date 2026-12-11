# Competitor & Ecosystem Analysis

Sources fetched live for this audit: agentskills.io (spec + overview), `anthropics/skills`,
`vercel-labs/skills` (CLI), `vercel-labs/agent-skills`, `trailofbits/skills`. Microsoft/Google/
OpenAI positions are evidenced from the local skill catalog + Trail of Bits' marketplace
docs (no separate fetches needed for the conclusions drawn). Rule applied throughout:
**identify gaps, never copy content** — and mind licenses (below).

## The field

| Player | What they ship | License | Distribution | Verification story |
|---|---|---|---|---|
| **agentskills.io / skills-ref** | The spec + reference validator (`skills-ref validate`) | Apache-2.0 | Spec site | Structural validation only |
| **Anthropic (`anthropics/skills`)** | Example + document skills (pdf/docx/pptx/xlsx), creative/enterprise set, `skill-creator` with init/package/validate scripts, template | Apache-2.0 (most) | Claude plugin marketplace + skills.sh | “Test thoroughly in your own environment” disclaimer; no eval harness shipped |
| **Vercel Labs (`vercel-labs/skills`)** | The `npx skills` CLI: install/list/update/remove, lock file with per-skill SHA-256 hash, 75+ agent targets, discovery (skills.sh) | MIT | npm (`skills`), Node ≥22.20 | Lock-hash integrity on install/restore; telemetry (opt-out) |
| **Vercel (`vercel-labs/agent-skills`)** | 8 deep framework skills (react-best-practices, web-design-guidelines 100+ rules, writing-guidelines 80+, react-native, view-transitions, composition, deploy, optimize) | MIT | `npx skills add` + per-release immutable artifacts + discovery index | Rule-count audits; no published activation evals |
| **Trail of Bits (`trailofbits/skills`)** | Security-research plugin marketplace: SAST (CodeQL/Semgrep/SARIF), fuzzing, trailmark code-graph/taint, smart contracts, differential review, `code-improver` loop, `open-sourcing`, second-opinion (Codex/Antigravity) | **CC-BY-SA-4.0** | Claude Code + Codex marketplaces, ChatGPT workspace import (`marketplace.json` + `agents/openai.yaml`) | `make check` ≈ CI locally; trophy-case bugs |
| **Microsoft / Google / OpenAI** (via local catalog) | Vendor skill-creators tied to their stacks (Azure/Foundry via Learn MCP; Agent Platform/Gemini; Codex plugin system reading Claude marketplace format) | varies | Vendor CLIs/marketplaces | Vendor evals (generally closed) |
| **Local ECC catalog** (~311 skills) | `skill-creator`, `write-a-skill` (Pocock, MIT), `effective-agent-skills`, `skill-inspector`, domain reviewers | mixed (check per skill) | OpenCode/Claude skill dirs | Mixed; strong authoring tooling |

## Where Open Skillbook is ahead

1. **Deterministic verification breadth.** 42 stdlib-only auditors with flag+clean tests and
   an umbrella runner (`audit_project.py`, 27 auditors). No competitor ships general-purpose
   engineering linters at this breadth — Vercel's skills are prose rule lists, Anthropic's
   scripts serve document generation, Trail of Bits' tooling is security-niche and
   dependency-heavy (Semgrep/CodeQL/trailmark installs).
2. **Routing discipline.** Every description carries WHAT + WHEN + `Do not use`, role presets
   exist, and a tested router skill (`using-skillbook`) ships inside the pack.
3. **Honest evidence labeling.** `UNVERIFIED`/`BLOCKED`/`MANUAL` statuses, “setup paths ≠
   compatibility” disclaimers, limitations in every skill — competitors' READMEs overclaim by comparison.
4. **Zero-dependency portability.** No Node build, no pip installs, no network except one
   guarded probe. Runs identically in CI on 3 OSes.

## Real capability gaps (not content to copy — capabilities to build or adopt)

| Gap | Who has it | Open Skillbook today | Build/adopt |
|---|---|---|---|
| Spec validator in CI | agentskills.io `skills-ref` | Bespoke stricter validator (160-line cap) | Add pinned `skills-ref validate` as a second gate (P1) |
| Lock-file integrity guidance | Vercel CLI (`skills-lock.json`, computedHash) | Unpinned `npx skills` in README; no pin guidance | Document pinning + Node ≥22.20 (P0 docs) |
| Release discovery index | Vercel agent-skills (immutable per-skill artifacts + index on release) | Plugin manifest only; per-skill `version:` fields drift (48×1.0.0 vs plugin 1.7.0) | Generate manifest versions from one source; consider `skills.sh.json` (P1/P2) |
| Codex/ChatGPT marketplace metadata | Trail of Bits (`marketplace.json`, `agents/openai.yaml`) | Absent | Add if Codex is a target (D5) |
| Framework-deep skills | Vercel (React/Next 40+ rules, RN guidelines) | Generic frontend-state only | Decision D4 — likely *reference* Vercel's rather than duplicate |
| Document/media skills | Anthropic (pdf/docx/pptx/xlsx) | None | Out of scope unless D4 expands; do not fork Anthropic code without Apache notices |
| Security-depth tooling | Trail of Bits (SAST/fuzz/taint) | Regex/AST linters only | Reference, don't rebuild; maybe one `static-analysis`-style orchestrator skill (P2) |
| Live activation evals | Nobody publishes these well | Evals catalog exists, zero runs, zero negatives | **Build it** — this is winnable differentiation (P0) |
| Skill-authoring skill | Anthropic `skill-creator`, Pocock `write-a-skill` (both local) | None in-repo | Adapt locally-available MIT/Apache tooling with attribution (P1) |
| Subagent/loop orchestration skills | Local ECC catalog (planner, tdd-guide, loop-operator…) | Single-agent skills only | P2, only if the pack's audience wants multi-agent workflows |

## Licensing guardrails for borrowing

- **MIT** (Vercel, Pocock write-a-skill): safe to adapt with notice.
- **Apache-2.0** (Anthropic, spec): safe with license/NOTICE retention.
- **CC-BY-SA-4.0** (Trail of Bits): share-alike — **do not copy text/scripts into this MIT
  repo**; link/reference only.
- Local catalog skills: check each file's stated license before adapting (several are
  third-party derivatives; `skill-creator` local copy is an AAS-modified variant — verify
  against upstream `anthropics/skills` before reuse).

## Positioning conclusion

Open Skillbook should not chase Vercel's framework depth or Anthropic's document skills.
Its defensible niche is **evidence-first engineering judgment with deterministic checkers**.
The winning move is measurement: publish activation/execution results per harness
(§6 of the Repository Audit) — no competitor does this credibly today.
