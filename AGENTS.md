# Repository Instructions (`open-skillbook`)

This repository contains portable, model-agnostic, and agent-agnostic skills organized by category under `skills/<category>/<skill-name>/`.

## Core Standards
- Follow the [Agent Skills specification](https://agentskills.io) and `CONTRIBUTING.md`.
- Keep each skill one category level deep under `skills/<category>/<skill-name>/` (`ui-ux`, `web`, `rag`, `backend`, `security`, `engineering`) so `npx skills` discovers it automatically without `--full-depth`.
- Register any added/moved skill paths in `.claude-plugin/plugin.json` (checked by `scripts/validate_skills.py`).
- Keep top-level YAML frontmatter keys within `name`, `description`, `license`, `compatibility`, `allowed-tools`, and `metadata` (`compatibility` is the spec top-level field; `metadata.version` is generated — run `python3 scripts/generate_manifests.py` after catalog changes).
- Avoid proprietary agent tool names, hardcoded home paths (`~/.claude/`, `/Users/...`), and provider-specific prompt syntax.
- Include `references/audit-template.md` (or output template) and concrete `## Examples` + `## Limitations` in every skill so outputs remain structured and accurate across any model.
- Keep optional helper scripts Python 3.10+ standard-library-only (compatible with macOS, Windows, and Linux) and document pure manual/static fallbacks.

## Required Checks Before Commit
Run from repository root:
- macOS / Linux: `python3 scripts/validate_skills.py && python3 evals/score_ablation.py && python3 scripts/audit_project.py . && python3 -m unittest discover -s tests -v`
- Windows: `py -3 scripts/validate_skills.py; if ($?) { py -3 evals/score_ablation.py }; if ($?) { py -3 scripts/audit_project.py . }; if ($?) { py -3 -m unittest discover -s tests -v }`
