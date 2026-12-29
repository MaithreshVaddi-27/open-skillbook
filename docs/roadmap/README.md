# Open Skillbook — Deep Audit & Innovation Roadmap (`docs/roadmap/`)

**Audit Baseline:** commit `1e1fbda` (`main`), 2026-12-29  
**Execution Status (updated 2026-12-29, `v1.9.0`):** All in-repo phases (**0, 1, 2, 3, 4 tooling + initial live OpenCode/Antigravity smokes, and 5 — all 18/18 innovation backlog skills**) plus follow-up Wave 2 script bugfixes, deepened thin references, anti-cheat verifier hardening, parallel `audit_project.py`, `docs/CATALOG.md`, `docs/GROWTH_AND_BENCHMARKS.md`, and `pyproject.toml` are implemented for **`v1.9.0`** (`a4f650b` → `0cd79c1` → `ccf01da` → `bc5554e` → `2964a64` → `1f5d6d4` → `f2c821d` → `8bf6f25` → `17fab9c` → `3535adc` → `v1.9.0`): **68 skills**, **62 stdlib helpers (`32` auto-scan, `30` targeted-cli)**, **219 refs**, **85 golden cases**, **177 trigger cases (`68/68` pos & neg)**, **21 deterministic verifier tasks**, **7 role packs** (`catalog.json`), `0` `rglob(` in `skills/`, and `0`-finding self-audit (`2.21s` parallel). Only external/auth-gated items remain open (live Claude/Codex/Droid/Cursor/Gemini/Copilot smokes, `n>=10` multi-model A0-vs-A2 LLM evals, `skills.sh` re-index `R10`, Antigravity global path conflict `R4`). *(Tables below preserve the original `1e1fbda` read-only baseline snapshot for historical auditability.)*

## Evidence Labeling Convention

Every claim in this planning suite carries an explicit epistemic label:

- **`[VERIFIED]`** — Directly observed by reading repository files or executing commands in this session (paths, line numbers, outputs cited).
- **`[EXTERNAL]`** — Retrieved from external primary/secondary sources during research (cited with source name/URL).
- **`[HYPOTHESIS]`** — Informed architectural judgment not yet backed by paired comparative runtime evidence.
- **`[RECOMMENDATION]`** — Proposed engineering change, design, or sequence pending maintainer approval.

## Deliverable Navigation Map

| Document | Deliverables Covered | Contents |
| :--- | :--- | :--- |
| [01-executive-audit-and-current-state.md](01-executive-audit-and-current-state.md) | #1 Executive Audit & #7 Repo/Docs Improvements | Verified strengths, 10 confirmed defects (incl. live-reproduced P1 exit-code bug), depth & SkillsBench saturation gap, challenged architectural decisions, repo/docs consolidation plan |
| [02-skill-by-skill-matrix.md](02-skill-by-skill-matrix.md) | #2 Skill-by-Skill Findings & Action Matrix | Complete 50-skill audit table: line/word/ref/script/eval/trigger metrics, analyzer type (`AST` vs `regex`), weaknesses, and concrete action (`RETAIN`, `DEEPEN`, `IMPROVE-SCRIPT`, `MERGE`, `REFRAME`) |
| [03-innovation-backlog.md](03-innovation-backlog.md) | #3 Innovation Backlog (18 Proposals) | 18 differentiated, non-generic specialist skill proposals across 8 underserved domains, `/15` scoring, deterministic tool specs, expected deltas, plus explicitly rejected generic ideas |
| [04-top-5-technical-designs.md](04-top-5-technical-designs.md) | #4 Top 5 Highest-ROI Technical Designs | Full engineering specs for the 5 highest-delta skills: real failure counterexamples, Mermaid state/decision flows, stdlib Python 3.10+ engine algorithms, CLI/JSON contracts, edge cases, adversarial benchmarks |
| [05-cross-harness-and-eval-architecture.md](05-cross-harness-and-eval-architecture.md) | #5 Cross-Harness & #6 Evaluation Framework | Canonical core + minimal generated adapters, capability detection, Windows `cmd.exe` safety, 5-level harness matrix, SkillsBench + `skill-creator`-informed eval architecture, statistical gates, native trigger evals |
| [06-implementation-plan-and-risks.md](06-implementation-plan-and-risks.md) | #8 Phased Plan & #9 Risks/Trade-offs/Questions | Phases 0–5 with dependency DAG, file scopes, binary acceptance criteria, risks/trade-offs, epistemic ledger, and approval-gate questions (Q1–Q8) |

## At-a-Glance Executive Verdict

| Area | Current State `[VERIFIED]` | Strategic Assessment |
| :--- | :--- | :--- |
| **Repo Health & CI** | 50 skills, 44 helper scripts, 6 repo scripts, 111/111 unit tests PASS, 3-OS × 3-Python CI | Strong structural hygiene; **3 silent contract/security defects** missed by tests and prior audits |
| **Umbrella Runner (`audit_project.py`)** | 32/44 scripts registered (28 run on self); 12 scripts unregistered | **Live P1 bug reproduced:** 4/5 tested P0-only auditors (`browser-storage`, `interface-craft`, `finops-iac`, `numerical-stability`) return exit `2` (`complete: false`) on P1-only targets |
| **Catalog Depth** | `SKILL.md` median ~75L (~830W); `references/` median **777 words**; 34/44 scripts regex-only | Crisp cheat sheets, not deep specialist engines; 2 skills (`website-launch-readiness`, `ui-ux-laws`) account for 10,295 ref words |
| **Measured Capability Delta** | Own `ABLATION_RESULTS.md`: A0 no-skill **24/26 (92.3%)** vs A2 **25/26 (96.2%)**; 4/6 tasks + `hard-14` saturated | **Core innovation crisis:** current tasks/skills mostly restate knowledge frontier LLMs already have, costing 3–8× reads for ~0 delta |
| **Trigger Verification** | **26/50 skills (52%)** have zero trigger coverage; **31/50 (62%)** have zero positive cases; 40-case live run P = **0.889** (below 0.90 gate), ~548K input tok/trial | High risk of false-confidence routing claims and unsustainable batched-prompt eval cost |
| **Cross-Harness Evidence** | 2/10 PASS project-scope (OpenCode, `agy`), 2/10 BLOCKED (Claude, Droid), 6/10 UNVERIFIED; `skills.sh` listing stale (52 incl. 3 retired) | Honest labeling exists in release docs, but `HARNESS_SUPPORT_MATRIX.md` and `README.md` contradict current evidence |
| **External Benchmark Anchor** | **SkillsBench (2026)** `[EXTERNAL]`: curated skills lift avg pass rate **33.9% → 50.5% (+16.6 pp)**; self-generated skills average **−1.3 pp** | Proves the payoff is in **hard, non-obvious, verifier-backed procedural depth** — not catalog size or checklist prose |

## Core Strategic Thesis

**Stop optimizing for catalog breadth and structural compliance theater. Optimize for measured delta over a no-skill frontier baseline using deterministic stdlib verification engines.**
