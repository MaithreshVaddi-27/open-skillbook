# Competitive Benchmark — inspection-grade comparison

Method and honesty constraint: competitor skills were **read** (fetched this evaluation),
not executed — none are installed, and installing them was not authorized. Comparisons are
therefore capability/coverage inspections plus our own fixture results, **not** head-to-head
execution benchmarks. No superiority is claimed beyond what the tables evidence.
Licenses respected: Anthropic Apache-2.0, Vercel MIT, Trail of Bits CC-BY-SA-4.0
(paraphrase only; no ToB text reproduced beyond short functional labels).

## 1. Skill creation: ours vs Anthropic `skill-creator` (Apache-2.0)

| Dimension | Anthropic skill-creator (fetched) | Open Skillbook `skill-authoring` (ours) |
|---|---|---|
| Core loop | Interview → draft → test prompts → run with/without skill in parallel subagents → grade → iterate → package | Score gate → draft to skeleton → validate → script tests → eval cases → manifest sync (one change-set) |
| Eval automation | Bundled: trigger-eval runner (20 queries ×3 runs, 60/40 train/test split, description optimizer loop), grader/comparator/analyzer subagent specs, aggregate benchmark script (pass rate, tokens, duration with variance), review viewer | `evals/score_ablation.py` scores paired result files *if produced*; trigger cases exist (24) but **no runner, no grader, no viewer, no timing capture** |
| Timing/token capture | Explicitly captures `total_tokens`/`duration_ms` per subagent notification into `timing.json` | Not captured (this evaluation's subagent notifications carried no token totals) |
| Packaging | `package_skill.py` → `.skill` artifact | Generated manifests only; no `.skill` packaging |
| Repo-specific gates | None (generic) | Validator (100-line cap, top-level `compatibility`, version sync, safety clause), umbrella self-audit, generated manifests — stricter structure, weaker measurement loop |
| Trigger guidance | “Pushy” descriptions, undertrigger warning, 20-query sets with near-misses | Same principles adopted (600-char target, Do-not-use, near-miss case required) |

**Verdict:** Anthropic's creator is materially stronger on *evaluation machinery* — the exact
machinery this evaluation had to hand-roll with subagents. Ours is stronger on repo-internal
consistency gates. Highest-value adoption (license-clean, Apache-2.0 with notices): a trigger
runner (20 queries ×3, train/val split) and per-run timing capture. Until then, `skill-authoring`
claims standard compliance, not measured activation quality.

## 2. Frontend performance: ours vs Vercel `react-best-practices` (MIT)

Vercel's skill carries **70 prioritized rules in 8 categories** (waterfalls, bundle, server,
client fetching, re-renders, rendering, JS micro-opts, advanced), each rule its own file with
bad/good code — deep, React/Next-specific, progressive disclosure per rule.
Our `frontend-state-and-data-fetching` is framework-agnostic (races, hydration determinism,
optimistic rollback, cancellation) with a deterministic auditor — a different slice:
Vercel wins on React-specific performance breadth (rerender/bundle rules we simply don't have);
ours wins on correctness hazards Vercel's list underplays (stale-response commits,
post-unmount updates, optimistic overwrite). These are complements, not substitutes —
hence the standing decision: reference Vercel, don't duplicate (Uniqueness 0 for a clone).
No execution comparison was run (Vercel skill not installed).

## 3. CI security: ours vs Trail of Bits `agentic-actions-auditor` (CC-BY-SA-4.0)

ToB's skill is a deep methodology for one niche: AI-agent actions in GitHub Actions —
9 attack vectors (env-var intermediary, direct expression injection, CLI data fetch,
PR-target checkout, error-log injection, subshell expansion, eval of AI output, dangerous
sandboxes, wildcard allowlists), cross-file resolution of composite/reusable workflows,
remote-repo analysis, rationalization pre-emption, and data-flow-traced findings.
Our `cicd-and-container-hardening` covered general Actions/Docker hardening with a script,
but had **none** of the AI-agent vectors. **Gap closed during this evaluation** (original
rules, no ToB text copied): direct prompt injection (P0), env-intermediary heuristic (P1),
dangerous sandbox config (P1), wildcard allowlist (P1) in `audit_pipeline_and_docker.py`,
plus `references/ai-agent-actions.md` — verified by new unit test. Remaining ToB advantages
we do not match: cross-file resolution, remote analysis mode, per-action secure-default
profiles, and data-flow trace formatting. Ours remains broader (Dockerfiles, OIDC, lockfiles)
and ships a deterministic auditor; ToB's is analysis guidance without a bundled scanner.

## 4. What this means

No executed head-to-head wins are claimed. Where competitors are stronger (eval automation,
React rule depth, AI-action methodology depth), the gap is named and, for the CI vectors,
partially closed with license-clean original work. Where ours is stronger (42→44 tested
stdlib auditors, umbrella runner, honest UNVERIFIED labeling, catalog-wide gates), the
evidence is the test suite and sweeps in the Final Report — not benchmark rhetoric.
