# Agent Skills Repository

Portable, model-agnostic, and agent-agnostic skills built on the open [Agent Skills specification](https://agentskills.io).

## Repository Layout

```text
.
├── skills/                   # Installable, self-contained skills
│   └── website-launch-readiness/
├── scripts/
│   └── validate_skills.py    # Specification, link, and portability validator
└── tests/                    # Automated verification suites
```

## Available Skills

| Skill | Purpose | Portability |
| :--- | :--- | :--- |
| [website-launch-readiness](skills/website-launch-readiness/SKILL.md) | Evidence-led 25-domain website pre-launch and production readiness audit (security, jurisdiction-aware privacy, SEO/social, Core Web Vitals, WCAG 2.2 AA, forms/anti-abuse, UX, DNS/deployment ops). | Pure Markdown core; optional zero-dependency Python 3.9+ probe (`scripts/preflight_probe.py`); optional browser/Lighthouse adapters. |
| [ui-ux-laws](skills/ui-ux-laws/SKILL.md) | Audit, improve, and engineer websites/web apps using 20 UX laws, Gestalt psychology, Nielsen heuristics, and WCAG 2.2 AA criteria with tradeoff resolution and minimal-diff preservation. | Pure portable Markdown + lazy-loaded references; optional browser/DevTools verification. |

## Installing a Skill

Copy or symlink any folder inside `skills/` into your agent's skills directory:

- **Project-local (cross-agent):** `.agents/skills/<skill-name>` (or agent-specific `.claude/skills/`, `.cursor/skills/`, `.gemini/skills/`, `.codex/skills/`)
- **Global:** your agent's user-level skills directory

## Validation

Run the repository validator and test suite after any skill change:

```bash
python3 scripts/validate_skills.py
python3 -m unittest discover -s tests -v
```
