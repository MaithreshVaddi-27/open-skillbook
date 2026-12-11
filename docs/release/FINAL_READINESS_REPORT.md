# Final Readiness Report — Open Skillbook v1.8.0 (working tree, uncommitted)

**Auditor stance:** principal maintainer who did not implement the preceding
work. Every figure below was re-executed during this audit against the
current tree (HEAD `0c689c0` + 195-entry uncommitted working tree). Nothing
was committed, tagged, or pushed.

## Verdict: CONDITIONAL

The catalog is releasable as v1.8.0 **once the conditions in §5 are met**.
No blocking defect was found; the conditions are evidence gaps (unrun CI
cells, unproven in-host activation), not code failures.

## 1. Verification executed in this audit

| Check | Command | Result |
| :--- | :--- | :--- |
| Spec validation (50 skills) | `python3 scripts/validate_skills.py` | exit 0 |
| Golden-case coverage | `python3 evals/score_ablation.py` | PASS — 65 cases, 100% skill coverage |
| Manifest drift | `python3 scripts/generate_manifests.py --check` | OK — 50 skills @ 1.8.0 |
| Umbrella self-audit | `python3 scripts/audit_project.py .` | 0 findings (28 auditors) |
| Unit tests | `python3 -m unittest discover -s tests` | **98/98 OK** |
| Workflow security audit | `audit_pipeline_and_docker.py .github/workflows/validate.yml` | exit 0 |
| Distribution smoke | `python3 scripts/distribution_smoke.py` | 9/9 checks (temp-dir installs, fake-HOME global, bad-agent, remove) |
| YAML validity | parse `.github/workflows/validate.yml` | OK |

## 2. Structural integrity (swept mechanically)

- **Inventory matches every published count:** 50 SKILL.md (ui-ux 5, web 6,
  rag 3, backend 9, security 7, engineering 20), 44 Python helpers,
  165 reference files, 7 assets, 15 test modules, 289 tracked files.
- **No broken references:** plugin.json lists exactly the 50 on-disk skill
  dirs; every README relative link resolves; every `references/…` pointer
  inside every SKILL.md exists on disk; distribution-doc links resolve.
- **No stale skill names in active surfaces:** retired names
  (`api-contract-and-security-audit`, `cloud-finops-and-cost-guardrails`,
  `web-motion-engineering`) appear only in historical audit/architecture
  docs and CHANGELOG history, nowhere in README/skills/evals.
- **Authoring standard conformance (validator-enforced, re-run green):**
  bodies ≤ 98 lines (cap 100), descriptions ≤ 563 chars (target 600),
  top-level `compatibility`, `metadata.version` in sync, untrusted-content
  clause in all 50, no `allowed-tools`, no duplicate script contents
  (md5 sweep), per-skill audit templates all distinct.
- **README accuracy:** catalog table = 50 rows with per-category counts
  matching disk; CI badge URL matches the `origin` remote; Node ≥ 22.20
  floor matches `skills@1.10.1` package engines (verified via npm).
- **Metric provenance:** evaluation docs quoted 96 tests; audits found
  97, then 98 after the DNS-pinning regression test. Docs patched to 98
  with the breakdown; all other figures (65 cases, 24 triggers,
  28 auditors, 44 scripts, 50 skills) re-derived from disk/commands above.

## 3. Security posture

- **Secrets:** pattern sweep (`sk_live_…`, `ghp_…`, `AKIA…`, private-key
  headers) over tracked sources — zero hits outside `tests/fixtures/`,
  where a synthetic fake key is deliberate test data. Auditors never echo
  secret values (regression-tested).
- **Unsafe execution:** no `eval`/`exec`/`shell=True` in any skill script
  (only the agent-surface auditor's own detection patterns mention them).
  One instance in `scripts/distribution_smoke.py` (Windows `npx.cmd`
  invocation) uses `subprocess.list2cmdline` quoting with fixed,
  code-controlled arguments — acceptable, and now Windows-correct.
- **CI security:** `permissions: contents: read`; all actions pinned to
  full SHAs (setup-node SHA fetched from GitHub in the distribution phase;
  own pipeline auditor passes the workflow).
- **Licenses:** MIT repo license present; third-party adaptations
  documented in `THIRD_PARTY_NOTICES.md` (Anthropic Apache-2.0, Pocock MIT;
  Trail of Bits CC-BY-SA-4.0 referenced by paraphrase only, no copied text).

## 4. Cleanup performed (reference-checked first)

Removed local-only junk with zero references and gitignore coverage:
`.DS_Store`, `.ruff_cache/`, `__pycache__/` trees. No tracked file was
deleted; no reference pointed at any of them. `git status` count unchanged
in kind (195 entries — pre-existing WIP + this audit's doc edits).

Fixes applied during audit: Windows argv quoting in the smoke script
(POSIX `shlex` quoting is wrong for `cmd.exe`), CHANGELOG retired-alias
claim corrected to match the tree, evaluation test counts 96 → 97.

## 5. Conditions for PASS

1. ~~**First CI run on the committed tree must be green**~~ **MET** —
   run 48745676054 (2026-12-11): 12/12 jobs success across
   Ubuntu/macOS/Windows × Python 3.10/3.12/3.13 plus the distribution
   job on all three OSes. Three real CI-only defects were found and
   fixed on the way (stderr-discarded smoke pipe, ANSI-split grep
   phrase, cp1252 decoding crash, runner Node < CLI engine floor).
2. **One in-host smoke per harness** before claiming live activation for
   it (procedure in `docs/distribution/HARNESS_SUPPORT_MATRIX.md`).
   Installer-level verification is complete; host-level is not.
3. ~~**Human commit decision**~~ **DONE** — maintainer approved commit/push;
   tree landed as `65256a2` + CI fixes through `c7d951c` on `main` and
   `review/skillbook-quality-audit`.

## 6. What "production-ready" means here

Proven (macOS, this tree): spec compliance, deterministic auditors,
temp-dir install/update/remove lifecycle, no-regression ablation vs
v1.7.0 on 5 comparable tasks (see `docs/evaluation/`). *Not* proven:
Linux/Windows execution, live activation in any host, skills.sh registry
listing, Codex plugin packaging. The CONDITIONAL verdict reflects exactly
that boundary — release the catalog, don't overclaim the platforms.
