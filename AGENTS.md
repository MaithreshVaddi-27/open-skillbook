# Repository Instructions (`open-skillbook`)

This repository contains portable, model-agnostic, and agent-agnostic skills under `skills/<skill-name>/`.

## Core Standards
- Follow the [Agent Skills specification](https://agentskills.io) and `CONTRIBUTING.md`.
- Keep top-level YAML frontmatter keys within `name`, `description`, `license`, `allowed-tools`, and `metadata` (place `compatibility` under `metadata.compatibility`).
- Avoid proprietary agent tool names, hardcoded home paths (`~/.claude/`, `/Users/...`), and provider-specific prompt syntax.
- Include `references/audit-template.md` (or output template) and concrete `## Examples` + `## Limitations` in every skill so outputs remain structured and accurate across any model.
- Keep optional helper scripts Python 3.9+ standard-library-only (compatible with macOS, Windows, and Linux) and document pure manual/static fallbacks.

## Required Checks Before Commit
Run from repository root:
- macOS / Linux: `python3 scripts/validate_skills.py && python3 -m unittest discover -s tests -v`
- Windows: `py -3 scripts/validate_skills.py && py -3 -m unittest discover -s tests -v`
