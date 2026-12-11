# Remaining Issues — prioritized

Ordered by release impact. "Evidence" is what an execution produced during
the evaluation/audit phases; nothing here is speculation presented as fact.

## P0 — release gates (must close before claiming full support)

| # | Issue | Evidence | Owner action |
| :--- | :--- | :--- | :--- |
| R1 | ~~Linux/Windows + Python 3.10/3.13 CI cells never executed~~ **FIXED** | Run 48745676054 on `main`: 12/12 jobs success (validate 3 OS × 3.10/3.12/3.13 + distribution ×3 OS), after fixing stderr/ANSI/Node-version/cp1252 failures the first runs exposed. Local-only gaps (interactive shells) remain untested by definition. | — |
| R2 | Live in-host activation: OpenCode + Antigravity **proven** (project scope); Claude Code + Droid auth-blocked; Codex/Cursor/Gemini/Copilot/Freebuff/FreeHand CLI absent | `scripts/harness_smoke.py` runs this cycle: opencode PASS (skill-tool event), agy PASS (loaded-skill reference), claude/droid exit 2 auth errors recorded in HARNESS_ACTIVATION_EVIDENCE.md | Log in to Claude/Droid (or set FACTORY_API_KEY) and rerun the smoke; install Codex/Gemini CLIs if those rows matter |
| R3 | Working tree mixes pre-existing user WIP with the v1.8.0 wave (195 status entries, 120 files changed) | `git status`/`git diff --stat` at audit time | Maintainer reviews/splits the diff at commit; nothing here is auto-committable |

## P1 — known limitations, documented, unfixed

| # | Issue | Notes |
| :--- | :--- | :--- |
| R4 | Antigravity global path conflict — **investigated, still unresolved**: fake-HOME probes lose auth; real-HOME probes time out (huge pre-existing global catalog); planted files cleaned up | Project path `.agents/skills/` live-verified via agy smoke. Prefer project installs; retest when agy gains a skills-list subcommand or on a clean machine |
| R5 | `npx skills update` stalls on local-path installs — **reproduced with `GIT_TERMINAL_PROMPT=0` + closed stdin (45 s timeout at banner)**, upstream CLI defect | Workaround (re-`add` + lock-hash check) documented. Registry installs untested for this hang |
| R6 | ~~`preflight_probe.py` DNS-rebinding residual~~ **FIXED** | Connections now dial the validated IP with original hostname preserved for Host/SNI (HTTP, HTTPS, TLS probe); regression test flips DNS answers public→private and asserts no connect to the private IP. Live-verified against example.com (HTTP 200, TLSv1.3). |
| R7 | Auditor precision/recall on real-world repos unmeasured | 44 scripts verified on fixtures/sweeps only; zero findings ≠ secure (stated in skills) |
| R8 | Ablation evidence is n=1/task, same model family, ceiling-limited | 4 of 6 tasks saturated all arms; multi-file adversarial fixtures needed to discriminate top-end quality |

## P2 — improvements worth doing next

| # | Improvement | Why |
| :--- | :--- | :--- |
| R9 | ~~Trigger-eval runner + timing capture~~ **DONE** — `scripts/trigger_eval.py` (split, 3-trial majority, P/R, timing, manual mode) + live results `evals/results/trigger-opencode.json` (P=R=1.0, caveats in SKILL_EVALUATION_REPORT.md) | Remaining Anthropic-only machinery: grader/comparator subagents, review viewer, description optimizer, `.skill` packaging |
| R10 | skills.sh registry listing verification | Discovery smoke passes locally; public listing never checked |
| R11 | Codex plugin packaging | Vendor-preferred distribution for Codex; currently folder-install only — don't market a plugin that doesn't exist |
| R12 | Freebuff/FreeHand vendor-doc research | Both UNVERIFIED with zero evidence; either verify or drop from target lists |
| R13 | Unify input-specific script interfaces | 7 helpers need bespoke args (documented wart from the sweep); a `--repo` default would cut misuse |
| R14 | Harder ablation fixtures (multi-file, misleading PR text, partial logs) | Current fixtures can't rank strong skills; see R8 |
| R15 | `restart` note: Codex/Cursor may need host restart after install | Vendor docs say Codex auto-detects but restart if missing; docs already hint reload paths per host |
| R16 | `skill-authoring` gate nit: completion checklist doesn't yet say 'leave `metadata.version` to the generator' (ablation draft hand-set 0.1.0, −0.5) | Measured in improved-arm ablation (3.5/4) | One-line gate addition next authoring pass |

## Explicitly not issues

- No secrets, no broken links, no missing references, no duplicate scripts,
  no oversized bodies (all ≤98/100 lines), no description overruns
  (≤563/600), no unpinned CI actions, no license violations found.
  Sweeps and commands are recorded in FINAL_READINESS_REPORT.md §1–3.
