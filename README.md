# Open Skillbook

Portable, model-agnostic, and agent-agnostic AI skills built on the open [Agent Skills specification](https://agentskills.io).

Designed to run consistently across **Claude Code, OpenCode, Droid, Antigravity CLI, Cursor, Codex, Gemini CLI, Windsurf, Cline, Roo Code, and Aider**, and across **Anthropic, OpenAI, Google, DeepSeek, Qwen, Meta, and Mistral** models.

## Skill Catalog

| Skill | Domain | Purpose | Runtime Footprint |
| :--- | :--- | :--- | :--- |
| [website-launch-readiness](skills/website-launch-readiness/SKILL.md) | Web & Production Ops | Evidence-led 25-domain pre-launch audit (security, jurisdiction-aware privacy, SEO/social, Core Web Vitals, WCAG 2.2 AA, forms/anti-abuse, UX, DNS/deployment ops). | Portable Markdown core; optional Python 3.9+ stdlib probe (`scripts/preflight_probe.py`); optional browser/Lighthouse adapters. |
| [ui-ux-laws](skills/ui-ux-laws/SKILL.md) | UI/UX Engineering | Audit, improve, and engineer interfaces using 20 UX laws, Gestalt psychology, Nielsen heuristics, and WCAG 2.2 AA criteria with tradeoff resolution. | Pure portable Markdown + lazy-loaded references; optional browser/DevTools checks. |
| [design-tokens-architect](skills/design-tokens-architect/SKILL.md) | Design Systems | Build and validate 3-tier token systems (W3C DTCG 2025.10, OKLCH, CSS vars, Tailwind v4 `@theme`), light/dark themes, and fluid type/spacing scales. | Portable Markdown core + optional Python 3.9+ stdlib WCAG contrast & alias verifier (`scripts/check_tokens.py`). |
| [ux-writing-and-microcopy](skills/ux-writing-and-microcopy/SKILL.md) | UX Content & i18n | Action-verb CTAs, What->Why->How error recovery, empty states, WCAG `3.3.4` destructive confirmations, and localization-safe parameterized templates. | Pure portable Markdown + lazy-loaded references. |
| [web-data-viz-and-dashboards](skills/web-data-viz-and-dashboards/SKILL.md) | Data Viz & Dashboards | Chart vs. table selection, Okabe-Ito colorblind-safe palettes, SVG `<table>` fallbacks, `tabular-nums`, responsive tables, and edge data states. | Pure portable Markdown + lazy-loaded references. |
| [responsive-and-i18n-layout](skills/responsive-and-i18n-layout/SKILL.md) | Layout & i18n | Intrinsic CSS Grid/Flexbox, `@container` queries, `dvh`/`svh`, RTL logical properties, bidirectional icons, and WCAG `1.4.10` / `1.4.12` resilience. | Pure portable Markdown + lazy-loaded references. |
| [web-motion-engineering](skills/web-motion-engineering/SKILL.md) | Motion & A11y | Compositor-only animations, interruptible transitions, View Transitions API, skeleton timing, and `prefers-reduced-motion` / WCAG `2.2.2` / `2.3.1` compliance. | Pure portable Markdown + lazy-loaded references. |

## Repository Layout

```text
open-skillbook/
├── .github/
│   └── workflows/
│       └── validate.yml                  # CI validation for skills & tests
├── skills/                               # Installable, self-contained skills
│   ├── design-tokens-architect/
│   ├── responsive-and-i18n-layout/
│   ├── ui-ux-laws/
│   ├── ux-writing-and-microcopy/
│   ├── web-data-viz-and-dashboards/
│   ├── web-motion-engineering/
│   └── website-launch-readiness/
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
cp -R skills/design-tokens-architect .agents/skills/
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
