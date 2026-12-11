# Skill Quality Matrix — all 52 skills ranked

Ranks: **EXCELLENT** · **GOOD** · **NEEDS_IMPROVEMENT** · **REWRITE** · **MERGE** · **DEPRECATE**
(0 deprecations recommended — see note). Tally: **8 EXCELLENT · 34 GOOD · 5 NEEDS_IMPROVEMENT ·
2 REWRITE · 3 MERGE · 0 DEPRECATE = 52.**

## Rubric (applied uniformly, from measured evidence)

Scored on: technical depth (SKILL+refs+script lines), correctness/specificity (concrete
numbers, current standards as sampled), completeness (workflow→verify loop, examples,
limitations), usability (trigger + `Do not use` boundary, routing clarity), token efficiency
(activation lines/words), portability (stdlib-only, fallbacks, no host lock-in), verification
(script tested flag+clean; assets).

- **EXCELLENT** — script ≥~150 lines of real logic *or* tested assets, specific rules,
  tight activation, no structural debt.
- **GOOD** — sound template execution; script tested or prose depth compensates. Default.
- **NEEDS_IMPROVEMENT** — missing deterministic helper where one is natural, thin refs for
  its role, or activation bloat/overlap without compensating depth.
- **REWRITE** — shape itself is the problem (mega-skill / near-cap bloat), not just polish.
- **MERGE** — trigger collision + shared target files with a named host skill; keep content, drop the second entry point.
- **DEPRECATE** — none. Even the weakest (`zero-slop`) has a tested script and distinct
  intent; deprecate only if its REWRITE is rejected (decision D2).

Metrics: `SKILL` = lines/words in `SKILL.md` · `refs` = reference lines · `script` = helper lines (0 = none).

## Ranking table (every skill)

| # | Skill (category) | Rank | SKILL | refs | script | Rationale (one line) |
|---|---|---|---|---|---|---|
| 1 | database-and-migration-safety (backend) | **EXCELLENT** | 75L | 86 | 129 | Lock-hazard linter + expand-contract depth; flagship-tier specificity. |
| 2 | feature-flags-and-experimentation (backend) | GOOD | 75L | 71 | 202 | Real SRM/flag math; leakage/peeking traps well covered. |
| 3 | incident-postmortem-and-runbooks (backend) | GOOD | 74L | 73 | 129 | Mitigate-first ordering is correct; auditor is shallowest of its tier. |
| 4 | observability-and-slo-engineering (backend) | GOOD | 74L | 80 | 133 | Cardinality/secret-log rules solid; generic across backends by design. |
| 5 | payments-ledger-and-billing-safety (backend) | **EXCELLENT** | 73L | 58 | 103 | Minor-unit/Decimal + webhook-state guards; small refs, high signal. |
| 6 | rate-limiting-and-quota-metering (backend) | GOOD | 74L | 71 | 130 | Spoof-proof identity + atomic reservation rules are the hard parts, covered. |
| 7 | realtime-streaming-and-ws (backend) | GOOD | 74L | 92 | 195 | CSWSH/slow-consumer depth good; script regex-only on protocol claims. |
| 8 | resilient-backend-workflows (backend) | NEEDS_IMPROVEMENT | 71L | 73 | **0** | Outbox/idempotency is scriptable (key presence, DLQ config) — auditor missing. |
| 9 | streaming-etl-and-memory-bounds (backend) | GOOD | 74L | 62 | 185 | Constant-memory rules concrete; poison-row handling well specified. |
| 10 | api-and-schema-evolution (engineering) | GOOD | 74L | 64 | 195 | Wire-diff script is real verification; designated MERGE host for #33. |
| 11 | behavioral-test-and-mutation-audit (engineering) | GOOD | 46L | 77 | 185 | Lean body + strong AST auditor; README-flagship but refs still thin. |
| 12 | change-verification-gate (engineering) | NEEDS_IMPROVEMENT | 56L | 60 | **0** | Its job is evidence-matching — a snapshot/diff checker script is the missing core. |
| 13 | cli-and-sdk-ergonomics (engineering) | GOOD | 74L | 63 | 180 | stdout/stderr/exit-code rules concrete and testable; auditor present. |
| 14 | data-correctness-and-invariants (engineering) | GOOD | 74L | 68 | 152 | TZ/Unicode/falsy traps are high-value, well-targeted. |
| 15 | dependency-and-build-hygiene (engineering) | GOOD | 74L | 62 | 215 | Manifest auditor earns its lines; upgrade-isolation advice sound. |
| 16 | e2e-and-browser-testing (engineering) | GOOD | 75L | 78 | 129 | Selector/wait laws correct; framework-agnostic (no Playwright-deep content). |
| 17 | env-config-and-monorepo-dx (engineering) | GOOD | 74L | 63 | 266 | Largest DX script; cycle/env drift checks are genuinely useful. |
| 18 | git-archaeology-and-conflict-resolution (engineering) | GOOD | 74L | 66 | 114 | Narrow, correct scope; marker scanner is simple but sufficient. |
| 19 | numerical-stability-and-scientific-computing (engineering) | GOOD | 52L | 54 | 217 | Lean body, serious script; niche audience, well served. |
| 20 | performance-and-concurrency-laws (engineering) | GOOD | 74L | 64 | 189 | AST blocking-call checks real; keep distinct from #21/#51. |
| 21 | profiling-and-benchmark-rigor (engineering) | GOOD | 74L | 52 | 168 | Comparator does noise-aware verdicts; refs thinnest of GOOD tier. |
| 22 | regex-safety-and-bounded-parsing (engineering) | **EXCELLENT** | 53L | 91 | 479 | Biggest auditor; ReDoS/linear-engine/bounds coverage is exemplary. |
| 23 | root-cause-debugger (engineering) | NEEDS_IMPROVEMENT | 40L | 60 | **0** | README hero skill is now the thinnest body+refs in the repo; needs its evidence-trace depth back or a helper. |
| 24 | spec-grilling-and-safe-refactor (engineering) | NEEDS_IMPROVEMENT | 38L | 75 | **0** | Thinnest `SKILL.md` in repo; decision protocol deserves more than 38 lines or explicit ref-loading gates. |
| 25 | state-machines-and-transition-invariants (engineering) | GOOD | 75L | 80 | 215 | Graph checks (unreachable/dead-end) are real verification, not vibes. |
| 26 | technical-review-and-adr-craft (engineering) | GOOD | 74L | 62 | 130 | Pushback discipline + ADR auditor; overlaps #12 by design, boundaries stated. |
| 27 | using-skillbook (engineering) | GOOD | 95L | 26 | **0** | Essential router; 1,341 words is heavy for routing — table duplicates README (drift risk, test-guarded). |
| 28 | zero-slop (engineering) | REWRITE | 84L | 97 | 151 | Mega-skill (prose+code+UI+commits = 4 skills); style-only core conflicts with one-concern rule. Split by surface or fold prose into #45; deprecate if neither (D2). |
| 29 | agent-context-and-tool-design (rag) | GOOD | 74L | 66 | 148 | Tool-consolidation/compaction rules current; add pointer to #32 security checks. |
| 30 | llm-eval-and-structured-outputs (rag) | GOOD | 75L | 79 | 212 | Judge-bias/leakage suite checker is strong; fast-moving area, needs dated citations. |
| 31 | rag-and-retrieval-architect (rag) | **EXCELLENT** | 77L | 109 | 186 | Only skill with eval asset + tenant-leak metrics; deepest refs in rag/. |
| 32 | ai-agent-and-llm-security (security) | **EXCELLENT** | 74L | 81 | 129 | Control/data-plane + server-side AuthZ framing is exactly right; untrusted-content discipline exemplary. |
| 33 | api-contract-and-security-audit (security) | MERGE → #10 | 79L | 87 | **0** (+asset) | Best content (RFC 9457 asset) trapped in a skill with no auditor and near-duplicate triggers vs #10. Merge security mode into `api-and-schema-evolution`. |
| 34 | applied-cryptography-and-key-hygiene (security) | **EXCELLENT** | 52L | 64 | 292 | Lean body, deep AST auditor (ECB/timing/RNG); key-rotation lifecycle covered. |
| 35 | auth-session-and-rbac-architect (security) | GOOD | 73L | 77 | 108 | Refresh-family/PKCE/JWT-pinning rules correct; smallest script in security tier. |
| 36 | cicd-and-container-hardening (security) | GOOD | 73L | 67 | 209 | Pwn-request/SHA-pin/OIDC checks mirror this repo's own CI — practices what it preaches. |
| 37 | cloud-finops-and-cost-guardrails (security) | MERGE → #39 | 52L | 57 | 243 | Same tf/yaml files as #39, second auditor in umbrella. Merge as cost mode of IaC hardening. |
| 38 | file-uploads-and-storage-safety (security) | GOOD | 75L | 94 | 211 | Zip-Slip/bomb/SVG-isolation depth matches threat model. |
| 39 | iac-and-kubernetes-hardening (security) | GOOD | 75L | 87 | 161 | Restricted-PSS/RBAC/NetPol core is right; designated MERGE host for #37. |
| 40 | synthetic-fixtures-and-pii-scrubbing (security) | GOOD | 54L | 68 | 225 | Lean body, serious scrubbing auditor; HMAC anonymization correctly specified. |
| 41 | aria-widgets-and-keyboard-a11y (ui-ux) | GOOD | 74L | 65 | 148 | APG keyboard/focus rules concrete; not a substitute for AT testing (says so). |
| 42 | design-tokens-architect (ui-ux) | **EXCELLENT** | 90L | 147 | 270 | Only skill with template assets + tested contrast math (hex+OKLCH) + DTCG checks. |
| 43 | interface-craft-and-hig (ui-ux) | GOOD | 61L | 74 | 173 | HIG/spring/surface rules specific; designated MERGE host for #50. |
| 44 | ui-ux-laws (ui-ux) | NEEDS_IMPROVEMENT | 127L | 293 | **0** | Deepest refs, heaviest activation; generalist overlaps 4 specialists. Shrink body, defer to specialists, keep 6-tier hierarchy. |
| 45 | ux-writing-and-microcopy (ui-ux) | GOOD | 86L | 126 | **0** | Prose skill rightly script-less; deep refs. Absorbs `zero-slop` prose surface if D2 splits it. |
| 46 | browser-storage-and-offline-sync (web) | GOOD | 53L | 106 | 166 | Lean body, deep quota/IDB refs; offline-queue idempotency well specified. |
| 47 | frontend-state-and-data-fetching (web) | **EXCELLENT** | 75L | 82 | 135 | Densest 75L body (952w): races/hydration/optimistic rollback all concrete + tested auditor. |
| 48 | responsive-and-i18n-layout (web) | GOOD | 82L | 121 | 120 | Intrinsic-layout/RTL depth good; CSS auditor is the simplest in web tier. |
| 49 | web-data-viz-and-dashboards (web) | GOOD | 79L | 105 | **0** (+2 assets) | HTML starters are its verification; chart-selection rules sound. No script needed. |
| 50 | web-motion-engineering (web) | MERGE → #43 | 80L | 119 | **0** | Good refs, no auditor, triggers collide with #43/#44. Merge into `interface-craft-and-hig`. |
| 51 | web-performance-and-cwv (web) | GOOD | 74L | 66 | 131 | CWV thresholds current (LCP/INP/CLS); lab-vs-field honesty present. |
| 52 | website-launch-readiness (web) | REWRITE | 156L | 491 | 590 | Best probe + evidence gate in repo, worst activation weight (1,949w, at 160-line cap). Move 25-domain table to refs; body → routing+gates only (~90L). |

## Cross-cutting notes

- **No DEPRECATE:** every skill has tests and a distinct trigger; removal candidates are
  handled as MERGE (content preserved) or REWRITE. Revisit only if D2 rejects the `zero-slop` split.
- **Script-less ≠ weak** for prose/process skills (#45, #49, #27 are GOOD). The NEEDS_IMPROVEMENT
  script-less four (#8, #12, #23, #24) are flagged because a deterministic check *exists* for
  their core claim (idempotency keys, snapshot matching, evidence traces) — or their bodies
  were compacted below useful depth in the working tree.
- **Thin-ref pattern:** GOOD-tier skills average ~65 ref lines. If depth is funded anywhere,
  fund #12/#23/#24 refs first (README hero skills), not new skills.
