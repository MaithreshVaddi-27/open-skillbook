# Open Skillbook

Portable, model-agnostic, and agent-agnostic AI skills built on the open [Agent Skills specification](https://agentskills.io).

Designed to run consistently across **Claude Code, OpenCode, Droid, Antigravity CLI, Cursor, Codex, Gemini CLI, Windsurf, Cline, Roo Code, and Aider**, and across **Anthropic, OpenAI, Google, DeepSeek, Qwen, Meta, and Mistral** models.

## Skill Catalog

| Skill | Domain | Purpose | Runtime Footprint |
| :--- | :--- | :--- | :--- |
| [website-launch-readiness](skills/website-launch-readiness/SKILL.md) | Web & Production Ops | Evidence-led 25-domain pre-launch audit (security, jurisdiction-aware privacy, SEO/social, Core Web Vitals, WCAG 2.2 AA, forms/anti-abuse, UX, DNS/deployment ops). | Portable Markdown core; optional Python 3.9+ stdlib probe (`scripts/preflight_probe.py`); optional browser/Lighthouse adapters. |
| [ui-ux-laws](skills/ui-ux-laws/SKILL.md) | UI/UX Engineering | Audit, improve, and engineer interfaces using 20 UX laws, Gestalt psychology, Nielsen heuristics, and WCAG 2.2 AA criteria with tradeoff resolution. | Pure portable Markdown + lazy-loaded references; optional browser/DevTools checks. |

## Repository Layout

```text
open-skillbook/
├── .github/
│   └── workflows/
│       └── validate.yml                  # CI validation for skills & tests
├── skills/                               # Installable, self-contained skills
│   ├── website-launch-readiness/
│   └── ui-ux-laws/
├── scripts/
│   └── validate_skills.py                # Agent Skills spec, link & portability linter
├── tests/                                # Automated verification suites
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Installation

### Cross-Agent Project Install
Copy or symlink any skill directory under `skills/` into your project's agent skills folder:

```bash
# Example: install into project-local cross-agent .agents/skills/
mkdir -p .agents/skills
cp -R skills/website-launch-readiness .agents/skills/
cp -R skills/ui-ux-laws .agents/skills/
```

Compatible target paths by tool:
- **Cross-agent standard:** `.agents/skills/<skill-name>/`
- **Tool-specific project folders:** `.claude/skills/`, `.cursor/skills/`, `.gemini/skills/`, `.codex/skills/`, `.opencode/skills/`

## Validation & Testing

Every skill is validated against the `agentskills.io` specification, portability rules (no hardcoded user paths or proprietary tool lock-in), and automated unit tests:

```bash
python3 scripts/validate_skills.py
python3 -m unittest discover -s tests -v
```

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md) for skill authoring standards. Released under the [MIT License](LICENSE).
