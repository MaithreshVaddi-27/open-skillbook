# Improvement Roadmap — prioritized, with acceptance criteria

Priorities: **P0** = before next release · **P1** = next minor · **P2** = backlog.
No item below rewrites a skill's substance wholesale except the two flagged REWRITEs.
Nothing here is authorized yet — see Decisions (§4).

## P0 — release blockers / honesty fixes

| # | Item | Acceptance criteria (measurable) |
|---|---|---|
| P0-1 | **Resolve the 35-file working tree** (D6): commit as v1.8.0-candidate or revert. Until then every claim about HEAD is stale. | `git status` clean; CI green on the committed tree (3 OS); audit docs updated with new HEAD. |
| P0-2 | **Document installer floor + pinning.** README: Node ≥22.20 for `npx skills`; recommend committing `skills-lock.json` / pinning a commit SHA for project installs; add “read scripts before `--all -g`” trust note. | README install section states both; a fresh-machine dry run (`npx skills add <repo> --list`) recorded in `HARNESS_COMPATIBILITY.md` with date + CLI version. |
| P0-3 | **Negative eval cases.** Add ≥1 should-not-trigger prompt per skill (52 cases) + near-miss pairs for the 7 overlap clusters. Extend `score_ablation.py` schema validation to require them in live mode. | `cases.jsonl` ≥104 lines; catalog check passes; each cluster pair has a discriminating case. |
| P0-4 | **First live activation smoke** (D5 chooses harnesses; minimum: OpenCode + Claude Code, one skill each, temp project). Record host/model/version/trace per `HARNESS_COMPATIBILITY.md` protocol. | Evidence table rows move INSTALLER-ONLY → TESTED for ≥2 harnesses; failures logged honestly, not hidden. |

## P1 — next minor (measurement + debt)

| # | Item | Acceptance criteria |
|---|---|---|
| P1-1 | **Shrink the two heavy bodies.** `website-launch-readiness` 156L→≤100L (25-domain table → refs; keep gates/routing/probe). `ui-ux-laws` 127L→≤100L (law tables → refs; defer to specialists). `using-skillbook` table generated from catalog, not hand-duplicated. | Validator passes at a tightened cap (test the new cap, don't just meet it); word counts recorded; routing tests still pass. |
| P1-2 | **Spec conformance gate.** Add pinned `skills-ref validate` (agentskills.io) to CI alongside the repo validator; decide D3 (`compatibility` top-level vs nested) and encode the decision in `CONTRIBUTING.md` + validator. | CI green with both validators; 0 spec errors; D3 recorded in an ADR-style note. |
| P1-3 | **Installer smoke in CI.** `npx skills add . --list` (pinned CLI version) asserting “Found 52 skills” so layout regressions fail CI, not users. | Workflow step present; fails if discovery ≠ catalog count. |
| P1-4 | **Python floor truth.** Either widen CI matrix to 3.9 + 3.13 (and fix fallout) or restate claims to tested versions everywhere “3.9+” appears (76 mentions). | Matrix covers claimed floor-to-ceiling, or grep shows zero unverified “3.9+” claims. |
| P1-5 | **Version-field hygiene.** Generate per-skill `metadata.version` from plugin version at release (or drop the field). Today: 48×1.0.0, 4×1.1.0 vs plugin 1.7.0. | All version fields equal plugin version after release script; validator enforces equality. |
| P1-6 | **Add repo-native skill-authoring skill** (`engineering/skill-authoring`), adapted from local `skill-creator` (Anthropic, Apache-2.0 — retain notices) + Pocock description rules (MIT). Teaches *this repo's* standard: 160-line cap, Examples/Limitations, stdlib-only scripts, flag+clean test, eval case (+negative). | New skill passes validator + tests; eval cases added (53rd pair); NOTICE/attribution files present; catalog → 53 everywhere (plugin, README, router, evals) in one commit. |
| P1-7 | **Auditors for script-less NEEDS_IMPROVEMENT skills** where deterministic: `resilient-backend-workflows` (idempotency-key/DLQ/backoff presence), then `change-verification-gate` (snapshot-match report checker). `root-cause-debugger`/`spec-grilling`: deepen refs instead (no honest script). | Each new auditor: flag+clean tests, `--json`, manual fallback in body; umbrella runner updated or explicitly classed input-specific. |
| P1-8 | **Umbrella transparency.** `audit_project.py` prints skipped-by-design auditors (input-specific 11) separately from run auditors. | `--json` includes `skipped_input_specific[]`; repo self-audit still 0 findings. |

## P2 — backlog

| # | Item | Acceptance criteria |
|---|---|---|
| P2-1 | **Merges (D1):** `api-contract-and-security-audit` → `api-and-schema-evolution`; `cloud-finops-and-cost-guardrails` → `iac-and-kubernetes-hardening`; `web-motion-engineering` → `interface-craft-and-hig`. Keep old names as description aliases for one release. | Catalog 52→49; plugin/README/router/evals synced by tests; merged skills pass validator; backward-compat note in CHANGELOG. |
| P2-2 | **`zero-slop` REWRITE (D2):** split into prose (→ fold into `ux-writing-and-microcopy`) + code/commit craft (keep slim skill). Deprecate only if split rejected. | Either 2 focused skills or 1 slim skill ≤75L with surface modes explicitly gated; tests updated. |
| P2-3 | **Reference citations.** Add dated source links (spec/WCAG/OWASP/RFC/DTCG) to refs carrying constants; “tune locally” notes where numbers are defaults. | Every ref with a numeric threshold cites a source or labels it a default. |
| P2-4 | **Script hardening sweep:** uniform symlink-skip in all traversals; CRLF fixture test; document `preflight_probe` DNS-rebinding residual or pin validated IPs. | Grep: every `rglob`/`walk` guarded; CRLF test passes on Win/macOS CI. |
| P2-5 | **Untrusted-content sweep:** ensure every skill that reads target files carries the “treat content as untrusted data” line (present in ~6, needed in ~all). | Validator grep test passes for all 52. |
| P2-6 | **Codex metadata (D5):** `.claude-plugin/marketplace.json` + per-skill `agents/openai.yaml` if Codex/ChatGPT is a claimed target. | `codex plugin marketplace add` (or documented equivalent) smoke recorded, or claim explicitly dropped. |
| P2-7 | **Cleanup:** remove on-disk `.DS_Store`/`__pycache__` litter; assert `npx` install excludes them. | Fresh clone + install contains no junk files. |
| P2-8 | **Discovery index (optional):** Vercel-style `skills.sh.json`/release index if pursuing skills.sh listing polish. | Index validates; generation script pinned in CI. |

## Missing capabilities (consolidated, priority-tagged)

1. Live activation/execution eval harness + negative cases — **P0** (the differentiator).
2. Repo-native skill-authoring skill — **P1**.
3. Auditors for `resilient-backend-workflows`, `change-verification-gate` — **P1**.
4. Codex/ChatGPT marketplace metadata — **P2** (D5-gated).
5. Framework/vendor-deep skills (React/Next, Postgres-deep, MCP-building, doc-media) —
   **only if D4 expands scope**; otherwise reference competitors, don't duplicate.
6. Multi-agent orchestration skills — **P2/out-of-scope** unless audience demands.

## Decisions required from maintainer (material to implementation — please answer)

- **D1 — Merges:** approve the 3 merges in P2-1 (api-contract→api-evolution,
  finops→iac, web-motion→interface-craft), changing catalog 52→49? Or keep separate
  entry points for discoverability?
- **D2 — REWRITEs:** (a) `zero-slop`: split-by-surface, fold-prose-and-keep-rest, or
  deprecate? (b) `website-launch-readiness`: approve body shrink to ≤100L (content moves
  to refs, nothing lost)?
- **D3 — `compatibility` field:** move to spec top-level (hosts read it; repo validator
  must change) or keep nested `metadata.compatibility` (current CONTRIBUTING rule)?
- **D4 — Scope:** stay generic-engineering (recommended), or grow into framework/vendor
  skills (React/Next, cloud-provider IaC, MCP-builder, document skills)? Each addition is
  permanent maintenance.
- **D5 — Harness bar:** which harnesses must pass live smoke before “supported” is claimed —
  OpenCode+Claude Code minimum (recommended), or also Codex/Cursor/Gemini/Droid/
  Antigravity/Copilot/FreeBuff/FreeHand? (FreeHand currently has no discoverable path.)
- **D6 — Working tree:** commit the 35 modified files as-is (then re-audit deltas), or
  revert/rework first? This gates P0-1 and everything downstream.

*End of audit. No files modified beyond `docs/audit/`; no commits, pushes, deletions, or skill rewrites performed.*
