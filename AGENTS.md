# Repository Instructions (`open-skillbook`)

This repository contains portable, model-agnostic, and agent-agnostic skills organized by category under `skills/<category>/<skill-name>/`.

## Core Standards
- Follow the [Agent Skills specification](https://agentskills.io) and `CONTRIBUTING.md`.
- Keep each skill one category level deep under `skills/<category>/<skill-name>/` (`ui-ux`, `web`, `rag`, `backend`, `security`, `engineering`) so `npx skills` discovers it automatically without `--full-depth`.
- Register any added/moved skill paths by running `python3 scripts/generate_manifests.py` (`py -3` on Windows) — never hand-edit `.claude-plugin/plugin.json`, `agents/openai.yaml`, or `metadata.version`.
- Keep top-level YAML frontmatter keys within `name`, `description`, `license`, `compatibility`, `allowed-tools`, and `metadata` (`compatibility` is the spec top-level field; `SKILL.md` target `<=150` lines, hard cap `250`).
- Avoid proprietary agent tool names, hardcoded home paths (`~/.claude/`, `/Users/...`), bare `python3 scripts/...` calls inside skills (use `<PY> <skill-dir>/scripts/...`), and provider-specific prompt syntax.
- Include `references/audit-template.md` (or output template), `## Examples`, `## Limitations`, and an untrusted-content safety note in every skill so outputs remain structured and accurate across any model.
- Keep optional skill helper scripts **self-contained** Python 3.10+ stdlib only (do not import repo-only `scripts/_common.py`), exit `1` on `P0`/`P1` findings (`0` clean, `2` error), emit `"count"` + `"findings"` under `--json`, use pruned `os.walk`, skip symlinks, and document pure manual/static fallbacks.

## Required Checks Before Commit
Run from repository root:
- macOS / Linux: `python3 scripts/validate_skills.py && python3 evals/score_ablation.py && python3 scripts/trigger_eval.py --runner lexical --check-coverage && python3 evals/runners/run_ablation.py --mode verify-only && python3 evals/runners/run_ablation.py --mode reference && python3 scripts/generate_manifests.py --check && python3 scripts/render_harness_matrix.py --check && python3 scripts/audit_project.py . && python3 skills/security/cicd-and-container-hardening/scripts/audit_pipeline_and_docker.py . && python3 -m unittest discover -s tests -q`
- Windows: `py -3 scripts/validate_skills.py; if ($?) { py -3 evals/score_ablation.py }; if ($?) { py -3 scripts/trigger_eval.py --runner lexical --check-coverage }; if ($?) { py -3 evals/runners/run_ablation.py --mode verify-only }; if ($?) { py -3 evals/runners/run_ablation.py --mode reference }; if ($?) { py -3 scripts/generate_manifests.py --check }; if ($?) { py -3 scripts/render_harness_matrix.py --check }; if ($?) { py -3 scripts/audit_project.py . }; if ($?) { py -3 skills/security/cicd-and-container-hardening/scripts/audit_pipeline_and_docker.py . }; if ($?) { py -3 -m unittest discover -s tests -q }`
