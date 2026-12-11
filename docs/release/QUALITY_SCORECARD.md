# Quality Scorecard — Open Skillbook v1.8.0 working tree

All scores from executions recorded in this audit and the evaluation phase
(`docs/evaluation/`). Scale: ✅ proven · 🟡 partially proven ·
🔴 failed/unproven. "Proven" requires a command run, not a document claim.

| Dimension | Score | Evidence |
| :--- | :--- | :--- |
| Spec compliance (50/50 skills) | ✅ | `validate_skills.py` exit 0; bodies ≤98/100 lines, descriptions ≤563/600 |
| Golden-case dataset | ✅ | 65 cases (100% coverage), 36 trigger queries (pos/neg/ambiguous/adversarial); `score_ablation.py` PASS |
| Unit tests | ✅ | 104/104 OK (`python3 -m unittest discover -s tests`) |
| Self-audit cleanliness | ✅ | 28 auditors, 0 findings (`audit_project.py .`) |
| Manifest/version consistency | ✅ | `generate_manifests.py --check` OK; plugin.json = 50 paths, all on disk |
| Task efficacy vs baseline | 🟡 | Ablation: A2 25/26 vs A1 19.5/22, 0 regressions; n=1/task, ceiling-limited |
| Activation precision/recall | 🟡 | Description-router simulation 24/24 ×2 runs (leakage + single-model caveats); host-native UNVERIFIED |
| Installer distribution (macOS) | ✅ | `distribution_smoke.py` 9/9: copy install, lock hash, list, duplicate, bad-agent, global, remove |
| Installer distribution (Linux/Windows) | ✅ | CI runs 48745676054 (main) and 48753435527 (review branch @0dcd6c8): distribution job green on Ubuntu/macOS/Windows; validate matrix 3 OS × 3 Pythons green |
| Cross-platform scripts | ✅ | macOS sweep 48×2, 0 tracebacks; CI matrix (3 OS × 3.10/3.12/3.13) green in runs 48745676054 + 48753435527 |
| Security (secrets/exec/injection) | ✅ | Sweeps clean; fakes never echoed; symlink escape + Stripe pattern + own-regex P0 found **and fixed** in evaluation phase |
| CI supply-chain hygiene | ✅ | `contents: read`, all actions SHA-pinned, own pipeline auditor exit 0 |
| Licenses/provenance | ✅ | MIT + THIRD_PARTY_NOTICES; CC-BY-SA material paraphrased only |
| Documentation accuracy | ✅ | Counts re-derived from disk (50/44/165/104/65/36); links swept, 0 broken |
| Live host activation (10 harnesses) | 🟡 | OpenCode + Antigravity project-scope PASS live (`harness_smoke.py`); Claude/Droid auth-blocked; Codex/Cursor/Gemini/Copilot/Freebuff/FreeHand CLI absent |
| Registry/plugin publishing | 🔴 | skills.sh listing unchecked; Codex plugin not packaged; Claude plugin manifest valid, marketplace install untested |

## Totals

- **Proven:** 12 dimensions · **Partially proven:** 3 · **Unproven:** 1 (registry/plugin publishing; 6 further harnesses absent/auth-blocked inside the partial row)
- **Known defects open:** 0 code defects. R1 (CI) and R3 (commit) closed
  2026-12-11; remaining gate is R2 (in-host activation smokes).
- **Overall verdict: CONDITIONAL** — v1.8.0 is committed, pushed, and
  CI-green on all three OSes; OpenCode + Antigravity activation is
  live-proven at project scope, other hosts remain UNVERIFIED until
  smoked (credentials/CLIs unavailable in the audit environment).
