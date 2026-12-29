# Cross-Platform Guide

What differs between macOS, Linux, and Windows for installing and running
Open Skillbook — and what is actually proven where.

## Provenance of claims

| Claim | macOS | Linux | Windows |
| :--- | :--- | :--- | :--- |
| `npx skills@1.10.1` discovery (`add . --list`) | ✅ executed (50 skills on v1.8.0; 68 pending push) | ✅ green (`52492430419` @ `ccf01da`, `52493488341` @ `bc5554e`; 68-skill run queued) | — (discovery smoke runs on Linux in CI) |
| Installer smoke (`scripts/distribution_smoke.py`) | ✅ 9/9 checks | ✅ v1.8.0 CI green | ✅ v1.8.0 CI green |
| Python stdlib helpers (62 skill scripts + 8 repo scripts) | ✅ unit tests + self-audit clean (see local run) | ✅ green (`52492430419` @ `ccf01da` 55 skills, `52493488341` @ `bc5554e` 59 skills) | ✅ green (`52492430419` & `52493488341`) |
| Live host activation | OpenCode + `agy` project-scope PASS (`root-cause-debugger` only); Claude/Droid BLOCKED | UNVERIFIED | UNVERIFIED |

The CI workflow (`.github/workflows/validate.yml`) runs validation, lexical trigger coverage, verifier fixtures, manifest drift checks, umbrella self-audit, CI/Docker audit, and unit tests on Ubuntu/macOS/Windows × Python 3.10/3.12/3.13, plus the `npx skills@1.10.1` distribution smoke on all three OSes.

## Paths

`~` means `$HOME` on macOS/Linux and `%USERPROFILE%` on Windows. Node's
`os.homedir()` honors `HOME` (POSIX) / `USERPROFILE` (Windows).

| Host | macOS / Linux | Windows |
| :--- | :--- | :--- |
| Claude Code global | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
| OpenCode global (native) | `~/.config/opencode/skills/` | `%USERPROFILE%\.config\opencode\skills\` |
| Universal / Codex global | `~/.agents/skills/` | `%USERPROFILE%\.agents\skills\` |
| Gemini CLI global | `~/.gemini/skills/` or `~/.agents/skills/` | `%USERPROFILE%\.gemini\skills\` or `%USERPROFILE%\.agents\skills\` |
| Droid global | `~/.factory/skills/` (native) | `%USERPROFILE%\.factory\skills\` |
| Copilot global | `~/.copilot/skills/` | `%USERPROFILE%\.copilot\skills\` |

Project paths are repo-relative and identical on every OS
(`.agents/skills/`, `.claude/skills/`, …). Always use forward slashes inside
skill files and config.

## Symlinks and junctions

- Default installer mode symlinks each agent directory to the canonical
  `.agents/skills/<name>/` copy. Claude Code and Codex explicitly follow
  symlinked skill folders.
- Windows: symlinks need Developer Mode or admin rights. **Use `--copy` on
  Windows** unless symlink creation is verified in your environment.
- Never commit symlinked files inside skill packages (`validate_skills.py`
  forbids symlinks under `references/`, `scripts/`, and `assets/`).

## Shells and command names

| Task | macOS / Linux (bash/zsh) | Windows PowerShell |
| :--- | :--- | :--- |
| Installer | `npx skills add …` | `npx skills add … --copy` |
| Python helper | `python3 scripts/…` | `py -3 scripts\…` (avoids Store stub `python3`) |
| Offline copy | `cp -R skills/*/* .agents/skills/` | `Get-ChildItem … \| Copy-Item -Recurse` (see `INSTALLATION.md`) |
| Env vars | `VAR=val cmd` | `$env:VAR="val"; cmd` |

## Python & Subprocess Safety (All Platforms)

- **Encoding:** explicit `encoding="utf-8"` throughout; `audit_project.py` and `scripts/_common.py` pass `PYTHONIOENCODING=utf-8` to subprocesses to avoid Windows `cp1252` failures.
- **Line endings:** `.gitattributes` pins LF for `.md/.py/.yml/.json`; parsers and validators normalize CRLF inputs.
- **No `shell=True`:** repository runners (`audit_project.py`, `harness_smoke.py`, `trigger_eval.py`, `distribution_smoke.py`, `scripts/_common.py`) resolve executables via `shutil.which`, invoke with `shell=False`, and reject Windows `.cmd`/`.bat` metacharacters (`%&|<>^!`).
- **No POSIX-only APIs:** helpers use Python 3.10+ stdlib only and avoid `fcntl`, `termios`, `pwd`, and executable-bit dependence.
- **Version floor:** Python **3.10+** (tested in CI on `3.10`, `3.12`, and `3.13`).

## Permissions

- Global installs write under your home config dirs — no elevation needed.
- Project installs write only inside the repo (`.agents/skills/`, agent dirs, `skills-lock.json`).
- Managed/enterprise policies (e.g. Claude Code `strictPluginOnlyCustomization`) may block project skills loudly in-host.
