# Remaining Issues — prioritized

Ordered by release impact. "Evidence" is what an execution produced during
the evaluation/audit phases; nothing here is speculation presented as fact.

## P0 — release gates (must close before claiming full support)

| # | Issue | Evidence | Owner action |
| :--- | :--- | :--- | :--- |
| R1 | ~~Linux/Windows + Python 3.10/3.13 CI cells never executed~~ **FIXED** | Run 48745676054 on `main`: 12/12 jobs success (validate 3 OS × 3.10/3.12/3.13 + distribution ×3 OS), after fixing stderr/ANSI/Node-version/cp1252 failures the first runs exposed. Local-only gaps (interactive shells) remain untested by definition. | — |
| R2 | Live in-host activation: OpenCode + Antigravity **proven** (project scope); Claude Code auth-blocked (still logged out); Droid billing-blocked (402 no subscription, re-probed Gate-3; detector fix D-07); Codex/Cursor/Gemini/Copilot/Freebuff CLI absent; **Freehand CLI now present** (0.1.4, global discovery proven, activation unverified) | `scripts/harness_smoke.py`: opencode PASS (skill-tool event), agy PASS (loaded-skill path reference; detector tightened D-02), claude/droid auth errors; `freehand skills`/`doctor` probes this cycle — see CROSS_HARNESS_EVIDENCE.md | Log in to Claude/Droid (or set FACTORY_API_KEY) and rerun the smoke; install Codex/Gemini CLIs if those rows matter; run a Freehand `-p` smoke if that row matters |
| R3 | ~~Working tree mixes pre-existing user WIP~~ **CLOSED** | Independent audit baseline: clean tree at `e49ae33` on `review/skillbook-quality-audit` | — (fix wave currently uncommitted by design, awaiting approval) |

## P1 — known limitations, documented, unfixed

| # | Issue | Notes |
| :--- | :--- | :--- |
| R4 | Antigravity global path conflict — **investigated, still unresolved**: fake-HOME probes lose auth; real-HOME probes time out (huge pre-existing global catalog); planted files cleaned up | Project path `.agents/skills/` live-verified via agy smoke. Prefer project installs; retest when agy gains a skills-list subcommand or on a clean machine |
| R5 | `npx skills update` stalls on local-path installs — **reproduced with `GIT_TERMINAL_PROMPT=0` + closed stdin (45 s timeout at banner)**, upstream CLI defect | Workaround (re-`add` + lock-hash check) documented. Registry installs untested for this hang |
| R6 | ~~`preflight_probe.py` DNS-rebinding residual~~ **FIXED** | Connections now dial the validated IP with original hostname preserved for Host/SNI (HTTP, HTTPS, TLS probe); regression test flips DNS answers public→private and asserts no connect to the private IP. Live-verified against example.com (HTTP 200, TLSv1.3). |
| R7 | Auditor precision/recall on real-world repos unmeasured | 44 scripts verified on fixtures/sweeps only; zero findings ≠ secure (stated in skills) |
| R8 | Ablation evidence is n=1/task, same model family, ceiling-limited — **fixtures expanded this audit, live runs pending** | Trigger 36→40 + golden 65→67; 40-case live run done (test P=0.889/R=1.0); hard arms run Gate-3 (hard-13: A0 2.5/3, A1/A2 3/3; hard-14 saturated 3/3 all arms); second-family BLOCKED-infra (Freehand gateway refused; alt-model checkpoint failure) | Start local gateway / fix alt-model session, then second-family predictions (manual mode); harder hard-14-style fixture if discrimination needed |

## P2 — improvements worth doing next

| # | Improvement | Why |
| :--- | :--- | :--- |
| R9 | ~~Trigger-eval runner + timing capture~~ **DONE** — `scripts/trigger_eval.py` (split, 3-trial majority, P/R, timing, manual mode) + live results `evals/results/trigger-opencode.json` (36-case snapshot: train P=R=1.0, test P=0.889/R=1.0; caveats in SKILL_ROUTING_EVALUATION.md) | Remaining Anthropic-only machinery: grader/comparator subagents, review viewer, description optimizer, `.skill` packaging |
| R10 | skills.sh registry listing **exists but stale** (52 skills incl. 3 retired, missing `skill-authoring`; 59 installs) | Live fetch this audit: `skills.sh/MaithreshVaddi-27/open-skillbook` | Re-fetched Gate-3: unchanged (52/59 installs). Close when listing shows 50 incl. `skill-authoring`. GitHub installs unaffected meanwhile |
| R11 | Codex plugin packaging | Vendor-preferred distribution for Codex; currently folder-install only (per-skill `agents/openai.yaml` adapters present 50/50) — don't market a plugin that doesn't exist |
| R12 | Freebuff vendor-doc research; Freehand activation | Freehand CLI present 0.1.4 (global `~/.freehand/skills/` discovery proven; project `.agents/skills/` probe negative; activation unverified). Freebuff still absent, zero evidence | Run Freehand `-p` smoke or drop Freehand from activation claims; verify Freebuff docs or drop it |
| R13 | Unify input-specific script interfaces | 7 helpers need bespoke args (documented wart from the sweep); a `--repo` default would cut misuse |
| R14 | ~~Harder ablation fixtures~~ **fixtures added, arms unrun** | `hard-13` (misleading PR text vs code vs shipped client, `tests/fixtures/api-v2/`), `hard-14` (partial log); trigger multi-file cases `pos-14`/`neg-20`. See R8 | Run A0/A1/A2 arms on the new fixtures to rank top-end quality |
| R15 | `restart` note: Codex/Cursor may need host restart after install | Vendor docs say Codex auto-detects but restart if missing; docs already hint reload paths per host |
| R16 | ~~`skill-authoring` gate nit~~ **FIXED (uncommitted)** | Gate bullet now reads "never hand-set `metadata.version` — leave it to the generator"; Gate-B re-measure 3.5/4 (behavior fixed; draft omits version placeholder line the generator needs to stamp) | Specify placeholder mechanics in gate/generator (insert-if-absent) next authoring pass |

## Explicitly not issues

- No secrets, no broken links, no missing references, no duplicate scripts,
  no oversized bodies (all ≤98/100 lines), no description overruns
  (≤563/600), no unpinned CI actions, no license violations found.
  Sweeps and commands are recorded in FINAL_READINESS_REPORT.md §1–3.
