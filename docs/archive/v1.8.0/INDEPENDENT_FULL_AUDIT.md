# Independent Full-Repository Audit — Open Skillbook

**Scope:** repository at baseline commit `e49ae3323d8aecc325ac1c515d4fca78fa849da1`
(branch `review/skillbook-quality-audit`, clean tree at audit start), plus the
fix wave described below (committed as `61008c9` and pushed to the review
branch after Gate-2 approval; no merge performed). Prior commits under review: `0dcd6c8` (trigger runner,
harness smoke, authoring gate), `e49ae33` (CI-evidence doc record). Prior
reports were treated as claims and re-executed, not trusted.

**Companion reports:** `DEFECT_REGISTER.md` · `SKILL_ROUTING_EVALUATION.md` ·
`CROSS_HARNESS_EVIDENCE.md` · `SECURITY_AND_PORTABILITY_AUDIT.md` ·
`FINAL_QUALITY_REPORT.md` (addendum) · `REMAINING_ISSUES.md`.

## Baseline (verified by execution)

| Item | Evidence |
| :--- | :--- |
| Branch / HEAD | `review/skillbook-quality-audit` @ `e49ae33`; `git status` clean; remote `origin` = `github.com/MaithreshVaddi-27/open-skillbook` |
| CI (branch, workflow_dispatch) | Run [48754459857](https://github.com/MaithreshVaddi-27/open-skillbook/actions/runs/48754459857) success, 12/12 jobs (validate 3 OS × Python 3.10/3.12/3.13 + distribution ×3 OS), incl. Linux discovery smoke; prior green runs 48753435527 (`0dcd6c8`), 48745676054 + 48746076460 (`main`) |
| Issues | `gh issue list` empty |
| Inventory (re-derived from disk) | 50 `SKILL.md` (ui-ux 5, web 6, rag 3, backend 9, security 7, engineering 20); 44 skill helper scripts + 6 repo scripts; 165 reference files; 7 assets; 16 test modules pre-fix; 389 tracked files |
| Plugin manifest | `.claude-plugin/plugin.json` lists exactly the 50 on-disk skills (script-checked, no missing/extra) |

## Gates re-executed at baseline (macOS, Python 3.12.16, Node v24.22.1)

```
python3 scripts/validate_skills.py            # exit 0, PASS 50/50 (~0.15 s)
python3 evals/score_ablation.py               # PASS, 65 cases, 100% coverage
python3 scripts/generate_manifests.py --check # OK, 50 skills @ 1.8.0
python3 -m unittest discover -s tests         # 104/104 OK (~13 s)
python3 scripts/audit_project.py .            # 0 findings (28 auditors)
python3 skills/security/cicd-and-container-hardening/scripts/audit_pipeline_and_docker.py .
                                              # 0 findings
python3 scripts/distribution_smoke.py --json  # 9/9 checks PASS (temp dirs only)
```

All prior-cycle gate claims reproduced at baseline. Baseline caveat: the
distribution smoke exercises `skills@1.10.1` via `npx` (network + npm cache);
CI is the multi-OS evidence, local macOS is one cell.

## Component findings (summary; detail in companions)

- **Architecture/modularity:** skills one category level deep; deterministic
  helpers in `scripts/` per skill; repo runners in `scripts/`. No duplicate
  script bodies (md5 sweep clean), no dead skills found (each owns distinct
  trigger surface; worst description-token Jaccard 0.24, no pair near
  confusion territory — see routing report). No broad rewrite justified.
- **Skill structure:** all 50 descriptions carry `Use when` + `Do not use`
  (verified by sweep), ≤563/1024 chars, bodies ≤98/100 lines, `## Examples`
  + `## Limitations` + untrusted-content clause present in all 50
  (validator-enforced except negative scope — see D-03).
- **CLI/distribution:** `npx skills` copy-install, lockfile hash, list,
  duplicate-tolerate, invalid-agent rejection, faked-HOME global, remove —
  all PASS locally and in CI. `skills update` hang on local installs
  reproduced again this cycle (upstream; workaround verified). Registry
  listing exists but is stale (see cross-harness report). Codex ships
  per-skill `agents/openai.yaml` adapters (50/50) but no marketplace plugin
  package — folder install only; do not market a plugin.
- **Security/portability:** clean sweeps (secrets, `eval`/`exec`, POSIX-only
  imports, 3.11+-only APIs in 3.10-targeted code); three `shell=True` sites
  all fixed-argv `list2cmdline` (verified by reading code); DNS-rebinding
  pinning verified in code + regression test; CI `contents: read`, all
  actions SHA-pinned. Detail in the security/portability report.
- **Evaluation harness itself:** two test-quality defects found and fixed
  (D-01 tie nondeterminism, D-02 detector false-pass). Live trigger scores
  from the prior cycle stand for their 36-case snapshot; 4 new cases added
  this cycle are **not** live-scored (see routing report).
- **Harnesses:** OpenCode + Antigravity project-scope PASS (prior cycle,
  detector now stricter — see D-02); Claude Code + Droid still auth-blocked
  (re-verified this cycle); Codex/Cursor/Gemini/Copilot/Freebuff CLIs absent;
  Freehand CLI now present with global-discovery evidence but no
  project-scope activation proof. See cross-harness report.

## Fix wave (this audit; committed `61008c9`)

Six evidence-backed defect fixes (D-01…D-05 code/docs + D-06 documented
upstream) plus R8 fixture expansion (trigger 36→40, golden 65→67, one
multi-file fixture). Full register with regression tests:
`DEFECT_REGISTER.md`. Post-fix gates: validator 50/50, ablation 67 PASS,
manifests OK, **110/110 tests OK**, umbrella 0/28, workflow audit 0,
distribution 9/9 (~7.7 s). Linux/Windows cells for the fix wave verified
in CI run 48762610795 on `61008c9` (12/12 success) after Gate-2 approval.

## What was NOT done (deliberate)

- No live trigger re-run (3 trials ≈ 60–100 s and ~0.54M input tokens each
  measured prior cycle) and no second-model-family run: new cases are
  plumbing-checked only. Cost/approval gate for maintainer.
- No R4 global-path re-probe (prior probes cost 240–300 s timeouts each and
  remain inconclusive); no credentials requested or used beyond read-only
  auth-status checks; no secrets read or printed.
- No new skills, no description rewrites (no pair justified churn), no
  dependency additions, no architecture changes.

## Gate-2 verification (Release Gate 2)

Fix wave re-inspected diff-by-diff against `DEFECT_REGISTER.md` (15 modified
+ 8 untracked entries; nothing staged; no secrets/generated artifacts/
unrelated changes found). Challenge review found one further defect —
**D-01b**: omitted predictions voted as null in `trigger_eval.py` — fixed
with `test_missing_prediction_does_not_vote_null`; plus stale scorecard
rows (FreeHand presence, counts) and reporting-wording corrections.
Final local gates: validator 50/50, ablation 67 PASS, manifests OK,
**110/110 tests OK**, umbrella 0/28, workflow audit 0, distribution 9/9.

**Gate A executed (approved):** committed `61008c9d52e2851c6cfcb04ac768a99c9d7ad0b5`,
pushed `review/skillbook-quality-audit` only; CI run
[48762610795](https://github.com/MaithreshVaddi-27/open-skillbook/actions/runs/48762610795)
**12/12 success** (3 OS × Python 3.10/3.12/3.13 + distribution ×3 OS).
**Gate B executed (approved core):** live 40-case OpenCode eval (3 trials,
4m20s, ~0.55M tokens/trial): test P=0.889/R=1.0, train P=0.909/R=1.0,
forbidden 0 — `evals/results/trigger-opencode-40.json`; authoring ablation
re-measure **3.5/4**. Gate-3 completion pass (merged to `main` by fast-forward after maintainer approval; main CI run 48767786651 12/12 on `3c2e2b4`): hard-13/hard-14 A0/A1/A2 arms
run (hard-13 discriminates weakly; hard-14 saturated); second-family
attempts BLOCKED-infra (Freehand gateway `127.0.0.1:20128` refused;
alt-model checkpoint failure — no scores fabricated); Droid re-probed as
billing-blocked 402 with detector fix D-07; registry re-fetch unchanged
stale; **111/111 tests**. Cannot-complete items: Claude/Droid/Freehand
activation (login/subscription/gateway), R4 (needs clean machine).
