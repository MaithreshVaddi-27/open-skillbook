# Contributing to Open Skillbook

Every skill under `skills/<category>/<skill-name>/` must be **model-agnostic**, **agent-agnostic**, and verified before committing.

## Structure Standards
- Organize skills one category level deep under `skills/` (`ui-ux`, `web`, `rag`, `backend`, `security`, `engineering`) so `npx skills` (`skills.sh`) and cross-agent loaders discover every `SKILL.md` automatically.
- Keep `.claude-plugin/plugin.json` in sync when adding, renaming, or moving skills.
- Follow both the [Agent Skills specification](https://agentskills.io) and strict `skill-creator` frontmatter rules:
  - Top-level frontmatter keys: `name`, `description`, `license`, `compatibility`, `allowed-tools`, `metadata` (`compatibility` is the spec top-level field, ≤500 chars; `metadata` holds generated `author`/`version` only).
  - `name`: lowercase alphanumeric + single hyphens (`<=64` chars), matching the leaf skill directory name and unique across all categories.
  - `description`: crisp WHAT + `Use when...` triggers + negative `Do not use...` scope (`<=1024` chars, no `<` or `>`).
  - Include `## Examples` (realistic input/output pairs), `Limitations`, and `references/audit-template.md` (or `references/*-template.md`) in `SKILL.md`, pushing deep details to `references/`.
- Avoid proprietary tool names, hardcoded home/editor paths (`~/.claude/`, `/Users/...`), and provider-specific prompt syntax in core workflows.
- Isolate any optional Python helper scripts to Python 3.10+ stdlib only (no POSIX-only modules), support `--json`, skip `SELF_PATH` so repo self-audits remain clean, and document pure manual/static fallbacks.
- Name unit test files under `tests/` by domain (`test_<domain>_skills.py`) rather than chronological batch labels.

## Verification Before Commit

```bash
# macOS / Linux
python3 scripts/validate_skills.py
python3 evals/score_ablation.py
python3 scripts/audit_project.py .
python3 -m unittest discover -s tests -v
```

```powershell
# Windows
py -3 scripts/validate_skills.py; if ($?) { py -3 evals/score_ablation.py }; if ($?) { py -3 scripts/audit_project.py . }; if ($?) { py -3 -m unittest discover -s tests -v }
```

Use conventional commit messages (e.g., `feat(skills): add <skill-name> skill`, `fix(skills): ...`, `docs: ...`).
