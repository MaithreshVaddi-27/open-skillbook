# Remaining Issues — prioritized

Ordered by release impact. "Evidence" is what an execution produced during
the evaluation/audit phases; nothing here is speculation presented as fact.

## P0 — release gates (must close before claiming full support)

| # | Issue | Evidence | Owner action |
| :--- | :--- | :--- | :--- |
| R1 | ~~Linux/Windows + Python 3.10/3.13 CI cells never executed~~ **FIXED** | Run 48745676054 on `main`: 12/12 jobs success (validate 3 OS × 3.10/3.12/3.13 + distribution ×3 OS), after fixing stderr/ANSI/Node-version/cp1252 failures the first runs exposed. Local-only gaps (interactive shells) remain untested by definition. | — |
| R2 | Live in-host activation unproven for every harness | Installer-verified placements only; no `claude`/`codex`/`droid`/`agy` session driven against an installed copy | Run the 5-step in-host smoke per harness (matrix doc); record host versions |
| R3 | Working tree mixes pre-existing user WIP with the v1.8.0 wave (195 status entries, 120 files changed) | `git status`/`git diff --stat` at audit time | Maintainer reviews/splits the diff at commit; nothing here is auto-committable |

## P1 — known limitations, documented, unfixed

| # | Issue | Notes |
| :--- | :--- | :--- |
| R4 | Antigravity global path conflict: vendor doc `~/.gemini/antigravity-cli/skills/` vs installer table `~/.gemini/config/skills/` | Project installs unaffected (`.agents/skills/`). Prefer project scope for Antigravity until resolved upstream; re-check on CLI upgrade |
| R5 | `npx skills update` stalls (>120 s) on local-path installs | Measured twice on macOS. Workaround (re-`add`) documented in UPDATE_AND_MAINTENANCE.md. Registry installs untested for this |
| R6 | ~~`preflight_probe.py` DNS-rebinding residual~~ **FIXED** | Connections now dial the validated IP with original hostname preserved for Host/SNI (HTTP, HTTPS, TLS probe); regression test flips DNS answers public→private and asserts no connect to the private IP. Live-verified against example.com (HTTP 200, TLSv1.3). |
| R7 | Auditor precision/recall on real-world repos unmeasured | 44 scripts verified on fixtures/sweeps only; zero findings ≠ secure (stated in skills) |
| R8 | Ablation evidence is n=1/task, same model family, ceiling-limited | 4 of 6 tasks saturated all arms; multi-file adversarial fixtures needed to discriminate top-end quality |

## P2 — improvements worth doing next

| # | Improvement | Why |
| :--- | :--- | :--- |
| R9 | Trigger-eval runner + timing capture (Anthropic `skill-creator` pattern, Apache-2.0) | Closes the biggest competitive gap found: measured activation + token/duration capture instead of hand-rolled subagent runs |
| R10 | skills.sh registry listing verification | Discovery smoke passes locally; public listing never checked |
| R11 | Codex plugin packaging | Vendor-preferred distribution for Codex; currently folder-install only — don't market a plugin that doesn't exist |
| R12 | Freebuff/FreeHand vendor-doc research | Both UNVERIFIED with zero evidence; either verify or drop from target lists |
| R13 | Unify input-specific script interfaces | 7 helpers need bespoke args (documented wart from the sweep); a `--repo` default would cut misuse |
| R14 | Harder ablation fixtures (multi-file, misleading PR text, partial logs) | Current fixtures can't rank strong skills; see R8 |
| R15 | `restart` note: Codex/Cursor may need host restart after install | Vendor docs say Codex auto-detects but restart if missing; docs already hint reload paths per host |

## Explicitly not issues

- No secrets, no broken links, no missing references, no duplicate scripts,
  no oversized bodies (all ≤98/100 lines), no description overruns
  (≤563/600), no unpinned CI actions, no license violations found.
  Sweeps and commands are recorded in FINAL_READINESS_REPORT.md §1–3.
