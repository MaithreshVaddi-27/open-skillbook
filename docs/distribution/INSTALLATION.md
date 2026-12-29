# Installation

Open Skillbook has **one canonical source**: this repository, with skills at
`skills/<category>/<skill-name>/SKILL.md`. Every harness adapter below is a
*copy or link from that source* — never a separately maintained copy. If a
skill differs between harnesses, something is wrong; reinstall from canonical.

## Prerequisites

- Node.js ≥ 22.20 with `npx` (the installer is the pinned Vercel `skills` CLI,
  invoked as `npx skills@1.10.1`). Check: `npx -y skills@1.10.1 --version`.
- Python ≥ 3.10 (`python3` on macOS/Linux, `py -3` on Windows) only if you
  run a skill's optional `scripts/` helper yourself. Skills work without it —
  every script documents a manual fallback in its skill body.

## Install with `npx skills`

```bash
# Preview what would install (no changes)
npx skills add MaithreshVaddi-27/open-skillbook --list

# Pick skills + agents interactively
npx skills add MaithreshVaddi-27/open-skillbook

# One skill, specific agents, this project only
npx skills add MaithreshVaddi-27/open-skillbook \
  -a claude-code -a opencode -s root-cause-debugger

# Everything, every detected agent, globally (user level)
npx skills add MaithreshVaddi-27/open-skillbook --all -g
```

Targeting (`-a <agent>`): `claude-code`, `opencode`, `codex`, `cursor`,
`droid`, `gemini-cli`, `github-copilot`, `antigravity-cli` are verified
installer flags (see the [support matrix](HARNESS_SUPPORT_MATRIX.md)). Omit
`-a` for the interactive picker, or use `-a '*'` for all **detected** agents.
An unknown agent name fails loudly (exit 1, `Invalid agents: …` plus the
valid list) — it never silently skips.

### Project vs global scope

| Scope | Where files land | Tracked by |
| :--- | :--- | :--- |
| Project (default) | `<repo>/.agents/skills/<name>/` (canonical) + agent dirs symlinked to it | `<repo>/skills-lock.json` — commit this |
| Global (`-g`) | `~/.agents/skills/<name>/` (canonical) + agent dirs symlinked to it | `~/.agents/.skill-lock.json` |

Agent-specific directories (`.claude/skills/`, `.opencode/skills/`, …) are
**symlinks into the canonical `.agents/skills/` copy**, so one install serves
every agent and edits at the canonical path apply everywhere. Project skills
take precedence over global ones in hosts that support both scopes (e.g.
OpenCode, Codex, Droid, Claude Code) — see per-harness notes in the matrix.

### Windows and symlink-free filesystems: `--copy`

Default installs symlink agent dirs to the canonical copy. On Windows
without Developer Mode/admin rights, or on filesystems that cannot symlink,
use copy mode — files are duplicated instead of linked, with identical
discovery results:

```powershell
npx skills add MaithreshVaddi-27/open-skillbook -a claude-code --copy
```

Copy-mode consequence: later updates do not propagate through a link; re-run
`add` (it overwrites and refreshes the lock hash) or `remove` + `add`. The
lockfile records `installMode: "copy"` vs `"symlink"` per skill.

### Role presets

Install a subset instead of all 52 — copy any preset block from the README
(`--skill` lists), e.g. frontend-only or security-only sets. Presets are
plain `--skill` selections over the same canonical source; there is no
separate preset content to drift.

## Offline / manual install (no `npx`)

```bash
# macOS / Linux — project install into the universal directory
git clone https://github.com/MaithreshVaddi-27/open-skillbook.git
mkdir -p .agents/skills
cp -R open-skillbook/skills/*/* .agents/skills/
```

```powershell
# Windows PowerShell
git clone https://github.com/MaithreshVaddi-27/open-skillbook.git
New-Item -ItemType Directory -Force -Path .agents\skills | Out-Null
Get-ChildItem open-skillbook\skills\*\*\* -Directory |
  Copy-Item -Destination .agents\skills\ -Recurse -Force
```

Manual copies are **not tracked** by `skills-lock.json`: `npx skills list`
won't show them and `update`/`remove` won't clean them. Delete the folders
by hand to uninstall. Prefer `npx` unless you are offline or auditing every
file before install (recommended before any global install: read each
skill's `scripts/` first).

## Claude Code plugin alternative

[`.claude-plugin/plugin.json`](../../.claude-plugin/plugin.json) registers all
52 skill folders for Claude Code plugin/marketplace discovery. This is a
second distribution surface over the same canonical folders — it does not
replace or duplicate the `npx` path. Plugin installs namespace skills as
`/open-skillbook:<name>`; verify in-host (see matrix for evidence level).

## Verify after install

```bash
npx skills list --json        # project installs
npx skills list -g --json     # global installs (-a <agent> filters further)
```

Then confirm discovery **inside your host** (e.g. Claude Code `/skills`,
Droid `/skills`, Gemini `/skills list`, OpenCode skill list) before relying
on automatic activation. Installer success proves files landed where the
host looks; it does not prove the host's model will invoke a skill on a
given prompt.

## Troubleshooting

| Symptom | Likely cause | Fix |
| :--- | :--- | :--- |
| `Invalid agents: …` | Typo'd `-a` value | Use a flag from the matrix; unknown names fail loudly by design |
| Skill installed but host doesn't show it | Wrong scope/path for that host, or host needs restart/reload | Check the matrix discovery path; Claude Code: `/reload-skills`; Codex: restart; Gemini: `/skills reload` |
| Symlink errors on Windows | No Developer Mode / admin rights | Reinstall with `--copy` |
| `npx` hangs or not found | Node < 22, or `npx` stub on PATH | Install current Node LTS; on Windows avoid the Microsoft Store `python3`/`npx` stubs |
| Duplicate skill names in host | Same skill installed project + global (or two sources) | Remove one scope: `npx skills remove <name>` (project) / `-g` (global). Precedence rules are in the matrix |
| Edited a skill, host still shows old text (copy mode) | Copies don't propagate | Re-run `add` for that skill, or edit the canonical `.agents/skills/` copy in symlink mode |

More: [update & maintenance](UPDATE_AND_MAINTENANCE.md) ·
[cross-platform guide](CROSS_PLATFORM_GUIDE.md) ·
[support matrix](HARNESS_SUPPORT_MATRIX.md)
