# Portability Test Report

Honesty rule for this report: a platform is **proven** only where commands actually ran.
Everything else is marked `UNVERIFIED` with the reason — CI configuration is not evidence.

## Results by environment

| Environment | Status | Evidence |
| :--- | :--- | :--- |
| **macOS** (local, Python 3.12.16) | **PROVEN** | Full gate suite + 98 unit tests + 48-script sweep + security fixtures, all executed this evaluation (results below) |
| **Linux** | **UNVERIFIED** | Docker CLI present but daemon not running (`docker.sock` missing); starting Docker Desktop was out of scope/side-effectful. CI matrix (`ubuntu-latest`) is configured for 3.10/3.12/3.13 but has not run on this uncommitted tree |
| **Windows** | **UNVERIFIED** | No Windows execution available locally. Design mitigations present (`py -3` documented, `PYTHONIOENCODING=utf-8` in umbrella runner, PowerShell recipes, no POSIX-only APIs found by inspection) — mitigations are not test results |
| **Python 3.10 / 3.13** | **UNVERIFIED** | Only 3.12 present locally. Static check: no `match`, `tomllib`, or other >3.10-only constructs in scripts; `X \| Y` annotations are deferred via `from __future__ import annotations` or legal at runtime ≥3.10. CI matrix will verify on push |

## Deterministic sweep (macOS, this evaluation)

48 Python entrypoints (44 skill scripts + `validate_skills.py`, `audit_project.py`,
`generate_manifests.py`, `score_ablation.py`) × {missing target, empty dir}:

- **0 tracebacks, 0 timeouts** across 96 invocations.
- Directory auditors: exit 2 with clear `Target not found` error on missing paths;
  exit 0 with empty findings on empty dirs. Exit-code contract (0 clean / 1 blocking /
  2 usage) held everywhere it applies.
- Input-specific tools exit 2 with usage errors on generic directory args (by design):
  `diff_wire_contracts.py` (needs old+new contracts), `compare_benchmarks.py` (baseline+
  candidate), `eval_retrieval.py` (`--eval`/`--corpus`), `check_tokens.py` (`--file`),
  `check_eval_suite.py` / `audit_tool_schemas.py` (explicit file), `preflight_probe.py`
  (`--repo`/`--url`). This interface variance is the main portability wart: a user must
  read each skill for its invocation shape. Documented per-skill; not unified in this wave.
- `audit_adrs.py` on an empty dir exits 1 (incomplete ADR set) — intended semantics, noted.

## Cross-platform hazards checked by inspection (not execution)

- No POSIX-only modules (`fcntl`, `termios`, `pwd`, `os.uname`) in any script (mechanical grep).
- Explicit `encoding="utf-8"` in audit scripts; CRLF target file handled correctly in test S6.
- `.gitattributes` pins LF for md/py/yml/json; validator normalizes CRLF in frontmatter.
- No executable-bit dependence (all scripts 0644, invoked via interpreter; `py -3` on Windows).
- Symlink policy now uniform for dir-scans (F1 fix); explicit-file tools follow named paths.
- Remaining known Windows unknowns: CP1252 console output if a user runs a bare
  `python` without the umbrella's `PYTHONIOENCODING`; `python3` Store-stub on PATH
  (docs give `py -3`); junction semantics differing from POSIX symlinks.

## Reproducing locally

```bash
python3 scripts/validate_skills.py
python3 evals/score_ablation.py
python3 scripts/generate_manifests.py --check
python3 scripts/audit_project.py .
python3 -m unittest discover -s tests -v
# Linux container alternative (when Docker daemon is up):
docker run --rm -v "$PWD:/repo:ro" -w /repo python:3.12 python3 -m unittest discover -s tests
```

## Verdict

macOS: proven for this working tree (98 tests + sweep green). Linux/Windows/Python-3.10/3.13:
**UNVERIFIED pending the CI run on commit** — the matrix to prove them exists in
`.github/workflows/validate.yml` (3 OS × 3.10/3.12/3.13 + pinned installer smoke), and
claiming those cells green before that run would be fabrication. First push after commit
is the acceptance test; any red cell blocks a “cross-platform” claim in release notes.

**Addendum (2026-12-11, post-commit):** acceptance test ran — GitHub Actions run
48745676054 on `main` finished 12/12 jobs success (validate matrix + distribution
job on Ubuntu/macOS/Windows). Linux/Windows/Python-3.10/3.13 cells are therefore
now CI-proven for this tree; interactive-shell behaviour on user machines remains
covered by the documented fallbacks, not by CI.
