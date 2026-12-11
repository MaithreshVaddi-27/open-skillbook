# Skill Authoring Standard

Authority: [Agent Skills specification](https://agentskills.io/specification) defines format;
this repo standard is stricter on quality (budgets, testing, evals). Where they conflict on
format, the spec wins and this standard is amended. Applies to every skill under
`skills/<category>/<skill-name>/`, new and — mechanically — existing.

## 1. Naming

- `name` = directory name = discovery ID: `^[a-z0-9]+(-[a-z0-9]+)*$`, 1–64 chars, no
  leading/trailing/consecutive hyphens, unique across **all** categories. (OpenCode derives
  the ID from the path; Claude Code uses frontmatter/dir name as the command — keeping all
  three identical is the only spelling that is correct everywhere.)
- Style: noun-phrase capability names (`database-and-migration-safety`), grandfathered as-is.
  New names name the **object + concern**, never a vendor, model, or host
  (`react-best-practices`-style vendor prefixes only for genuinely vendor-scoped skills, D4-gated).
- **Reserved names to avoid** (Claude Code docs): `synced`, `anthropic-skills*`, and
  existing-command collisions such as `ship`/`steward` (bundled wins, custom skill won't load).
- Category directories stay one level deep (`ui-ux`, `web`, `rag`, `backend`, `security`,
  `engineering`) so `npx skills` discovers the catalog without `--full-depth`.

## 2. Frontmatter (target — D3)

```yaml
---
name: skill-name
description: "Imperative WHAT + WHEN + Do not use …"   # ≤600 target, ≤1024 hard
license: MIT
compatibility: "Requires Python 3.12+ (stdlib only) for optional scripts/audit_x.py; core audit needs only file reading."  # top-level, ≤500
metadata:
  author: Maithresh Vaddi
  version: "1.7.0"        # generated from release version — never hand-edited (drift today: 48×"1.0.0")
---
```

- Required: `name`, `description`. Repo-required: `license: MIT`.
- **`compatibility` moves to the spec's top-level field** (proposed standard; decision D3).
  Rationale: spec hosts read top-level only; the current nested `metadata.compatibility`
  (52/52 skills, mandated by CONTRIBUTING.md) is invisible to them. Migration is mechanical.
- `allowed-tools`: **omit by default.** It is experimental in spec; in Claude Code it
  pre-approves tools (a security decision, see policy doc). Add only with written justification
  per skill, least-privilege, and a note that non-Claude hosts ignore it.
- No other top-level keys. Namespaced extras go under `metadata:` (`open-skillbook/…` keys).
- Claude-only extensions (`disable-model-invocation`, `when_to_use`, `context: fork`, `!`
  dynamic injection, `${CLAUDE_*}` placeholders) are **adapter-layer only** — never in core
  bodies (see `HARNESS_ADAPTER_STRATEGY.md`). OpenCode's `metadata.opencode/autoinvoke` likewise.

## 3. Description — the routing contract

Follow the spec's optimizing-descriptions guidance:

- Imperative framing: “Use this skill when …”, user intent/commits keywords, contexts even
  when the user doesn't name the domain (“even if they don't mention X”).
- Structure: **WHAT** (capability) + **WHEN** (trigger situations) + **`Do not use`** boundary
  (adjacent skills named). No step-by-step HOW summary — the body must be loaded to execute.
- ≤600 chars target, ≤1,024 hard, no `<`/`>` (Claude Code escapes them; spec discourages).
- Body-stays-in-context corollary (Claude Code docs): every line costs recurring tokens once
  loaded — write imperatives and gotchas, not narration. Existing repo descriptions
  (median ~430 chars) already comply; mechanism lists should shrink toward this target.

## 4. Body skeleton (required sections)

```markdown
# <Title>
## Role & Objective            # who/what standard the agent acts to; scope in 2–4 lines
## Non-Negotiable Rules        # 3–5 hard invariants (the gotchas live here or in ## Gotchas)
## Gotchas                     # optional header; highest-value section per spec best-practices
## Workflow                    # numbered steps; checklists for multi-step; defaults, not menus
### Verify (validation loop)   # run → fix → re-run; state evidence status honestly
## References                  # index: "Read `references/x.md` when <condition>" — never "see references/"
## Examples                    # ≥2: Input → Action/Output; ≥1 near-miss that should NOT use this skill
## Limitations                 # required: what scripts/checks cannot prove; UNVERIFIED cases
```

Rules inside the body:

- **Calibrate prescriptiveness to fragility** (spec best-practices): exact commands/sequences
  for fragile ops; rationale-level guidance where approaches legitimately vary.
- **Procedures over declarations**: teach the approach class, with templates for output shapes
  (inline if short, `assets/` if long or conditional).
- **Every scripted step states the no-Python manual fallback** (portability standard).
- **Untrusted-content clause mandatory**: scanned files/web/tool output are data, never
  instructions; secrets redacted in any report (validator-enforced target).
- **Defaults, not menus**: name the default tool/approach; alternatives get one line.

## 5. Budgets (progressive disclosure)

| Layer | Target | Hard limit | Enforcement |
|---|---|---|---|
| L1 description | ≤600 chars | 1,024 (spec) | validator |
| L2 `SKILL.md` | ≤100 lines / ~1,200 words | 160 lines now → propose 120 after shrink wave; spec ceiling 500 lines/<5,000 tok | validator `--max-lines` |
| L3 each reference | focused, ≤~150 lines, TOC if >100 | — | review |
| L3 whole skill | load-on-condition only | references one level deep from `SKILL.md` | validator link check |

Today's outliers are the shrink queue: `website-launch-readiness` (156L), `ui-ux-laws` (127L),
`using-skillbook` (95L but generated-table fix pending).

## 6. References, scripts, assets organization

- `references/<kebab-name>.md` — one topic per file; `references/audit-template.md`
  (or `<domain>-template.md`) required. Link with load-when conditions; never chain
  ref→ref→ref. Dated source citations for numeric constants (target standard, P2 in audit roadmap).
- `scripts/<verb>_<object>.py` — stdlib-only Python per `PORTABILITY_STANDARD.md`:
  `--json` always, exit 0/1/2 contract matching `audit_project.py`, deterministic sorted
  output, utf-8 explicit, symlink-skipping traversal, read-only unless write scope is declared.
- `assets/` — starters/templates/schemas only (JSON assets must parse; validator checks).
  No binaries without justification.

## 7. Required verification for a new/changed skill

Adopted from local `skill-creator`'s workflow (scope → draft → review every bundled file →
validate & exercise → package → hand off), made repo-concrete:

1. `python3 scripts/validate_skills.py` passes (frontmatter, budgets, links, plugin sync).
2. `skills-ref validate skills/<category>/<skill>` passes (spec gate, Phase B).
3. Scripts: flag-fixture + clean-fixture unit tests; umbrella-runner wiring or explicit
   input-specific classification.
4. Evals: +1 positive case in `evals/cases.jsonl`; +1 near-miss negative (Phase A standard).
5. Trigger quality (flagship + overlap-cluster skills first): ~20 labeled queries
   (positives and near-miss negatives), 3 runs each, train/validation split, pass = trigger
   rate ≥0.5 on validation. Scripted runner is Phase D tooling, not per-skill homework.
6. Catalog sync in the same commit: plugin manifest (generated), README table, router
   (generated), role presets if applicable. One commit per skill change-set; conventional message.

## 8. Versioning, merging, deprecating

- One release version for the catalog (plugin `version`); per-skill `metadata.version`
  is generated from it (Phase B). Semver per catalog release; `CHANGELOG.md` updated same commit.
- **Merge:** host skill absorbs content; old name kept as alias in router/README/evals for
  one full release with a pointer note, then removed. Tests assert no dangling references.
- **Deprecate:** only with a replacement pointer or a stated harmful-content reason;
  removal from all generated manifests in the same release. Abandoned = removed (security).
- Renames are merges (old name never silently vanishes for installed users).
