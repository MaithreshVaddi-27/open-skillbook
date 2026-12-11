# Cross-Platform Guide

What differs between macOS, Linux, and Windows for installing and running
Open Skillbook — and what is actually proven where.

## Provenance of claims

| Claim | macOS | Linux | Windows |
| :--- | :--- | :--- | :--- |
| `npx skills@1.10.1` discovery (`add . --list` → 50) | ✅ executed | CI step configured, **UNVERIFIED until first run** | **UNVERIFIED** |
| Installer smoke (copy install, lock, list, dup, bad-agent, global, remove) | ✅ 9/9 (`scripts/distribution_smoke.py`) | CI job configured, pending first run | CI job configured, pending first run |
| Skill Python helpers (44 scripts) | ✅ sweep + 96 tests executed | Static checks only (see below) | Static checks only |
| Live host activation (Claude Code, Codex, …) | ❌ UNVERIFIED everywhere | ❌ | ❌ |

The CI workflow (`.github/workflows/validate.yml`) runs the validation
matrix on Ubuntu/macOS/Windows × Python 3.10/3.12/3.13 and the distribution
smoke on all three OSes. Until a run on the committed tree is green, treat
Linux/Windows cells as *configured, not proven* — this working tree is
uncommitted at evaluation time.

## Paths

`~` means `$HOME` on macOS/Linux and `%USERPROFILE%` on Windows. Node's
`os.homedir()` honours `HOME` (POSIX) / `USERPROFILE` (Windows); the
distribution smoke relies on that for its faked-home global test, setting
both variables so it behaves identically everywhere.

| Thing | macOS / Linux | Windows |
| :--- | :--- | :--- |
| Claude Code global | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
| OpenCode global (native) | `~/.config/opencode/skills/` | `%USERPROFILE%\.config\opencode\skills\` |
| Universal global | `~/.agents/skills/` | `%USERPROFILE%\.agents\skills\` |
| Gemini global | `~/.gemini/skills/` or `~/.agents/skills/` | `%USERPROFILE%\.gemini\skills\` or `…\.agents\skills\` |
| Droid global | `~/.factory/skills/` (native) | `%USERPROFILE%\.factory\skills\` |
| Copilot global | `~/.copilot/skills/` | `%USERPROFILE%\.copilot\skills\` |

Project paths are repo-relative and identical on every OS
(`.agents/skills/`, `.claude/skills/`, …). Always use forward slashes inside
skill files and config; Windows APIs accept them, and it keeps one canonical
copy portable.

## Symlinks and junctions

- Default installer mode symlinks each agent directory to the canonical
  `.agents/skills/<name>/` copy. Claude Code and Codex explicitly document
  following symlinked skill folders.
- Windows: symlinks need Developer Mode or admin rights; junctions work
  without elevation for directories but tools differ in support. **Use
  `--copy` on Windows** unless you have verified symlink creation works in
  your environment. Copy mode was the mode used for cross-agent verification
  in this evaluation (files are regular files; `is_symlink()` is false).
- Never commit symlinked skill dirs to git expecting other clones to follow
  them on Windows without `core.symlinks` + privilege — commit the canonical
  `.agents/skills/` copy (or the repo's `skills/` source) instead.

## Shells and command names

| Task | macOS / Linux (bash/zsh) | Windows PowerShell |
| :--- | :--- | :--- |
| Installer | `npx skills add …` | `npx skills add …` (same; use ` --copy`) |
| Python helper | `python3 scripts/…` | `py -3 scripts\…` (avoid Store stub `python3`) |
| Offline copy | `cp -R skills/*/* .agents/skills/` | `Get-ChildItem … \| Copy-Item -Recurse` (see INSTALLATION.md) |
| Env vars | `VAR=val cmd` | `$env:VAR="val"; cmd` |

CI invokes everything as `python …` via setup-python, avoiding PATH-stub
differences entirely. Locally, prefer the explicit launcher (`python3` /
`py -3`) over bare `python`.

## Python runtime hazards (all platforms)

- **Encoding:** scripts read/write UTF-8 explicitly. On Windows consoles
  (cp1252), redirect output to a file or set `PYTHONIOENCODING=utf-8` if
  glyphs garble — the umbrella auditor sets this itself; ad-hoc runs may not.
- **Line endings:** `.gitattributes` pins LF for `.md/.py/.yml/.json`;
  helpers tolerate CRLF inputs (validator normalizes frontmatter).
- **No POSIX-only APIs:** helpers are stdlib-only and avoid `fcntl`,
  `termios`, `pwd`, signal edge cases, and executable-bit dependence
  (invoke via the interpreter, never `./script.py`).
- **Version floor:** Python ≥ 3.10 (no `match`/`tomllib`-era constructs;
  `X | Y` annotations deferred). CI matrix verifies 3.10/3.12/3.13 once run.

## Permissions

- Global installs write under your home config dirs — no elevation needed.
- Project installs write only inside the repo (`.agents/skills/`,
  agent dirs, `skills-lock.json`).
- Managed/enterprise machines may block skills (e.g. Claude Code managed
  settings `strictPluginOnlyCustomization`); that failure is loud in-host,
  not silent — check host policy docs if skills don't appear.
