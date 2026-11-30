# Contributing to Open Skillbook

Every skill in `skills/` must be **model-agnostic**, **agent-agnostic**, and verified before committing.

## Structure Standards
- Keep skills flat under `skills/<skill-name>/SKILL.md` so cross-agent loaders discover them automatically.
- Follow the [Agent Skills specification](https://agentskills.io):
  - `name`: lowercase alphanumeric + hyphens (`<=64` chars), matching the folder name.
  - `description`: clear WHAT + WHEN + negative triggers (`<=1024` chars).
  - Use progressive disclosure: keep `SKILL.md` concise and place deep domain rules in `references/`.
- Avoid proprietary tool names, hardcoded home/editor paths (`~/.claude/`, `/Users/...`), and provider-specific prompt syntax in core workflows.
- Isolate any optional script/browser integrations with documented zero-dependency fallbacks.

## Verification Before Commit

```bash
python3 scripts/validate_skills.py
python3 -m unittest discover -s tests -v
```

Use conventional commit messages (e.g., `feat(skills): add <skill-name> skill`, `fix(skills): ...`, `docs: ...`).
