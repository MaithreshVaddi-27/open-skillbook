# Security and Portability Report — continuous-quality cycle

## New scripts audited

| Script | Findings |
| :--- | :--- |
| `scripts/trigger_eval.py` | Subprocess uses list-form argv (Windows: `list2cmdline` + `shell=True` with fixed code-controlled argv; prompt is a quoted data argument). No network except the chosen runner. Catalog/case parsing is regex-extractive over repo files only. UTF-8/replace decoding (the cp1252 lesson from CI). |
| `scripts/harness_smoke.py` | Same subprocess pattern. Installs into `tempfile.TemporaryDirectory` only; copies (never symlinks) the canonical skill; `--dangerously-skip-permissions`/`--auto` scoped to throwaway projects containing no user code. Auth failures are reported as errors (exit 2), never laundered into passes. |
| Antigravity global probes | Planted copies in real `~/.gemini/...` dirs were removed in `finally` blocks; cleanup verified (`cleaned: True`) after every probe, including timeouts. Pre-existing directories were never touched (existence guard). |

Umbrella self-audit after all changes: **0 findings / 28 auditors**.
No `eval`/`exec` in new code. No new dependencies (stdlib only).

## Portability this cycle

- **macOS:** trigger runner live (3 OpenCode trials), harness smokes for
  OpenCode + Antigravity PASS live, Claude/Droid auth-blocked (recorded,
  not faked), 104/104 tests.
- **Linux/Windows:** no new local execution; previous cycle's CI run
  48746076460 (12/12 green incl. Windows distribution smoke, which
  exercises the same `list2cmdline`/UTF-8 patterns the new scripts reuse)
  remains the platform evidence. New scripts are covered by unit tests
  that run in that same CI matrix on the next push — **not yet pushed**
  (awaiting maintainer approval), so treat Linux/Windows for the new
  scripts as *test-covered, CI-pending*, honestly labeled.
- **Encoding:** both new scripts decode subprocess output as UTF-8 with
  `errors="replace"` from the start — the Windows cp1252 crash class from
  last cycle's CI cannot recur here.
- **Line endings/paths:** no POSIX-only APIs; temp dirs via `tempfile`
  (honours platform TEMP); no executable-bit dependence.

## Remaining security/portability notes

- `agy` global-path conflict (R4): still unresolved upstream ambiguity;
  project-path installs are live-verified, global probes inconclusive
  (fake-HOME auth loss; real-HOME timeouts). Guidance unchanged.
- `skills update` local-install hang (R5): reproduced with
  `GIT_TERMINAL_PROMPT=0` + closed stdin — upstream CLI defect, workaround
  documented. Not repository-fixable.
- Harness smoke runs hosts with auto-approve flags inside empty temp
  projects; never point it at a real repository.
