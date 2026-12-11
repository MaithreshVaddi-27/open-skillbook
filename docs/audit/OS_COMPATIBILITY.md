# OS Compatibility Assessment (macOS · Linux · Windows)

Evidence: repo CI matrix (`.github/workflows/validate.yml`), `.gitattributes`, static
inspection of all 45 Python files, local macOS run (Python 3.12: validator, evals,
umbrella audit, 89 tests — all green). Remote CI covers HEAD at Python 3.12 on all three
OSes; the 35-file working-tree delta is locally verified on macOS only.

## What is portable by construction

- **No shell scripts.** Every helper is a `.py` file invoked as
  `python3 <script>` (macOS/Linux) or `py -3 <script>` / `python <script>` (Windows).
  Zero `chmod +x` dependence (all files `644`; shebangs harmlessly ignored on Windows).
- **Stdlib-only.** Mechanical import scan of all 45 Python files: **zero non-stdlib imports**
  (no PyYAML requirement — `validate_skills.py` falls back to a strict stdlib frontmatter
  parser when PyYAML is absent; CI exercises the fallback path since nothing installs it).
- **No POSIX-only APIs.** No `os.uname`, `fcntl`, `termios`, `pwd`/`grp`, `/tmp` literals,
  or `shell=True` execution in repo code. `scripts/audit_project.py` passes
  `PYTHONIOENCODING=utf-8` to subprocesses — the correct Windows-console encoding guard.
- **Encoding hygiene:** explicit `encoding="utf-8"` in 44/45 files; `.gitattributes`
  pins `eol=lf` for md/py/yml/json, so checkouts don't CRLF-poison skill files;
  the frontmatter parser normalizes CRLF→LF before parsing.
- **Path handling:** `pathlib` throughout; README gives both POSIX and PowerShell
  (`Copy-Item`) offline-copy recipes; no hardcoded `/Users/…` paths (validator enforces).

## Risks and gaps

| # | Issue | Severity | Detail |
|---|---|---|---|
| 1 | **Python floor untested** | P1 | Skills/scripts claim “Python 3.9+” (76 mentions) but CI runs **3.12 only**. No `tomllib`/`match`/3.10+ syntax found (future-annotations used), so 3.9 likely works — but “likely” ≠ tested. Either add 3.9+3.13 to the matrix or restate the floor as “3.12 tested”. |
| 2 | **`python3` on Windows** | P2 | Bare `python3` may hit the Microsoft Store stub. Docs already give `py -3` first-alternatives in most skills; sweep for any bare-`python3`-only instructions. |
| 3 | **CRLF target files** | P2 | Auditors read *user* files with universal-newline mode (Python default translates CRLF→LF) — mostly safe, but line-oriented regexes with `$` anchors and byte-offset reporting can drift on CRLF inputs. No CRLF fixture in tests. Add one. |
| 4 | **Symlink policy uneven** | P2 | 26/45 files skip symlinks during traversal; the rest may follow them (loops, escaping the target tree, duplicate findings). Windows junctions/short paths untested. Uniform skip + loop guard recommended. |
| 5 | **Case-insensitive filesystems** | P3 | Validator's duplicate-name check is case-sensitive; on Windows/macOS-default APFS a `Foo`/`foo` collision would pass validation yet collide on install. Theoretical at current naming. |
| 6 | **Installer prerequisites undocumented** | P1 | README says “Requires Node.js (`npx`)”; the Vercel CLI requires **Node ≥22.20**. Windows/macOS/Linux users on older Node get installer failures unrelated to this repo. Document the floor (see Roadmap). |
| 7 | **Long paths / unicode argv** | P3 | No evidence of breakage; `pathlib` + utf-8 argv handling in CPython are fine. Untested, low risk. |
| 8 | **`.DS_Store` litter** | P3 | Ignored by git (not tracked) but present in category dirs on disk; a manual `cp -R skills/*/*` install would copy junk into host skill dirs (the `npx` installer hash excludes `__pycache__` but verify `.DS_Store` handling). Cheap cleanup + `npx` install-smoke assertion. |

## Verdict per OS

- **Linux:** strongest — CI-native, no known issues. **PASS (CI-evidenced, 3.12).**
- **macOS:** locally executed end-to-end for this audit (all gates green). **PASS (locally evidenced, 3.12).**
- **Windows:** CI matrix includes `windows-latest` and the design (stdlib, `py -3`,
  PowerShell recipes, utf-8 env) is Windows-aware; not locally executed here.
  **PASS-with-caveats (CI-evidenced for HEAD; working-tree delta macOS-only).**
- **Python versions other than 3.12:** **UNVERIFIED** on every OS until the matrix widens (issue 1).
