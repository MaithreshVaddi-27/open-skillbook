# Portability Standard

Goal: every skill works with file-reading alone; every script works wherever Python does.
Evidence base: `docs/audit/OS_COMPATIBILITY.md` (Phase 1). This standard turns its findings
into enforceable rules. “Supported” below means **CI-tested**, nothing vaguer.

## 1. Platforms and versions (target — decision D7)

| Surface | Standard |
|---|---|
| OS | Ubuntu + macOS + Windows (latest runners), CI matrix always 3-OS |
| Python | **Floor = tested matrix.** Near-term target: 3.10 / 3.12 / 3.13 in CI; docs may claim only versions in the matrix. The current blanket “3.9+” claim (76 mentions) is non-compliant until 3.9 joins CI or the claim is restated — D7 picks one. Syntax must stay within the floor (`from __future__ import annotations`; no `tomllib` <3.11, no `match` <3.10 unless floor allows). |
| Node | Only for the `npx skills` installer path: **≥22.20** (Vercel CLI requirement), documented in README install section. Not a runtime dependency of any skill. |
| Shell | None required. All automation is Python invoked explicitly; docs give POSIX and PowerShell spellings side by side. No `chmod +x`, no shebang dependence (files are 0644 by design). |

## 2. Script contract (all `scripts/*.py`, repo and skill-level)

1. **Stdlib only.** Zero third-party imports; optional-dependency branches (e.g. PyYAML in
   the validator) must have a tested stdlib fallback. New deps require a security-review note
   (policy doc) — default answer is no.
2. **Interface:** argparse CLI; `--json` always available (findings list with `P0–P3`
   severities, matching `audit_project.py`); human-readable default output otherwise.
3. **Exit codes:** `0` clean/no blocking findings · `1` P0/P1 findings present ·
   `2` usage/IO error. This is already the umbrella runner's enforced contract — now universal.
4. **I/O safety:** read-only by default; any write must be declared in the skill body and
   confined to the target tree. No network except skills that declare it (today:
   `preflight_probe.py` only), and then SSRF-guarded + bounded + secret-redacting.
   No `shell=True`, no `eval/exec` of target content, no `pickle`.
5. **Traversal:** skip symlinks uniformly (today 26/45 files — sweep to 45/45), skip
   `.git`/`node_modules`/`__pycache__`/build dirs, deterministic sorted output.
6. **Encoding/text:** explicit `encoding="utf-8"`; tolerate CRLF target files (normalize
   newlines before line-anchored regexes — add CRLF fixture, audit P2-4); unicode paths safe.
7. **Placeholders in docs:** `<PY>` = `python3` (macOS/Linux) or `py -3` (Windows),
   `<skill-dir>` = directory containing the activated `SKILL.md`. Defined once
   (Authoring Standard), never redefined per skill.
8. **Manual fallback mandatory:** every scripted workflow states the no-Python/no-shell
   manual procedure. A skill that only works with its script is non-portable by definition.

## 3. File and path rules

- LF line endings via `.gitattributes` (md/py/yml/json pinned); forward slashes in all docs.
- No hardcoded home/user paths, no host-specific tool names in core bodies (validator-enforced).
- Case-sensitive uniqueness checks must also lowercase-compare (Windows/APFS collisions).
- Reference links relative, one level deep, verified by validator; `assets/` JSON must parse.

## 4. CI requirements (target workflow)

```text
for os in [ubuntu, macos, windows]:
  for python in [floor … ceiling per D7]:
    validate_skills.py → skills-ref validate (Phase B) → score_ablation.py
    → audit_project.py . --json → cicd auditor on repo → unittest discover
    → npx skills discovery smoke (pinned CLI, count == catalog)   (Phase B)
```

Actions SHA-pinned, `permissions: contents: read` (today's posture — keep). A version is
“supported” only while this matrix runs it green; dropping a version is a CHANGELOG event.

## 5. Portability fixtures (target additions to tests)

CRLF-input repo · unicode-path repo · symlinked-file repo · `.DS_Store`-littered skill tree
(installer must exclude junk). Each auditor tier gains the fixtures relevant to its traversal
code, rather than 42 newborn tests.
