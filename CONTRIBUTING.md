# Contributing to Open Skillbook

Every skill under `skills/<category>/<skill-name>/` must be **model-agnostic**, **agent-agnostic**, and verified before committing.

## Structure Standards
- Keep `skills/<category>/<skill-name>/` **one category level deep** (`ui-ux`, `web`, `rag`, `backend`, `security`, `engineering`) so `npx skills` (`skills.sh`) and cross-agent loaders discover every `SKILL.md` automatically without `--full-depth`.
- Keep `.claude-plugin/plugin.json`, `docs/CATALOG.md`, and per-skill `agents/openai.yaml` generated via `<PY> scripts/generate_manifests.py` — never hand-edit generated manifests or `metadata.version`.
- Register any new script in `catalog.json` (`auditor_modes.auto_scan` matching `scripts/audit_project.py`, or `auditor_modes.targeted_cli`), and assign each skill to exactly one role pack in `catalog.json`. Optional dev tooling (`pyyaml`, `ruff`) is configured in `pyproject.toml` for `uv run`, with zero runtime dependencies.
- Follow both the [Agent Skills specification](https://agentskills.io) and repository authoring rules:
  - Top-level frontmatter keys: `name`, `description`, `license`, `compatibility`, `allowed-tools`, `metadata` (`compatibility` is the spec top-level field, ≤500 chars; `metadata` holds `author` and generated `version` only).
  - `name`: lowercase alphanumeric + single hyphens (`<=64` chars), matching the leaf skill directory name and case-insensitively unique across all categories.
  - `description`: crisp WHAT + `Use when...` triggers + negative `Do not use...` scope (`<=1024` chars, target `<=600` chars, no `<` or `>`).
  - Progressive disclosure budget: `SKILL.md` target `<=150` lines (hard cap `250` lines); push deep playbooks into `references/` with load-when pointers and zero symlinks inside skill packages.
  - Include `## Examples` (realistic input/output pairs incl. a near-miss), `## Limitations`, an untrusted-content safety clause, and `references/audit-template.md` (or `references/*-template.md`).
- Avoid proprietary tool names, hardcoded home/editor paths (`~/.claude/`, `/Users/...`), and bare `python3 scripts/...` calls (use `<PY> <skill-dir>/scripts/...` inside skills).
- Keep optional skill helper scripts **self-contained Python 3.10+ stdlib only** (do not import repo-level `scripts/_common.py`), use pruned `os.walk(..., topdown=True, followlinks=False)`, skip symlinks, emit JSON with `count` + `findings` under `--json`, exit `1` on **`P0` or `P1`** findings (`0` clean, `2` error), skip `SELF_PATH`, avoid `shell=True`/dynamic code execution, and document pure manual/static fallbacks.
- Add ≥1 golden rubric in `evals/cases.jsonl`, ≥1 positive + ≥1 near-miss negative query in `evals/trigger-cases.jsonl`, and (for deterministic tasks) a verifier-backed task under `evals/tasks/<skill>/<task-id>/`.
- Name unit test files under `tests/` by domain (`test_<domain>_skills.py`) rather than chronological batch labels.

## Verification Before Commit

```bash
# macOS / Linux
python3 scripts/validate_skills.py && \
python3 evals/score_ablation.py && \
python3 scripts/trigger_eval.py --runner lexical --check-coverage && \
python3 evals/runners/run_ablation.py --mode verify-only && \
python3 evals/runners/run_ablation.py --mode reference && \
python3 scripts/generate_manifests.py --check && \
python3 scripts/render_harness_matrix.py --check && \
python3 scripts/audit_project.py . && \
python3 skills/security/cicd-and-container-hardening/scripts/audit_pipeline_and_docker.py . && \
python3 -m unittest discover -s tests -q
```

```powershell
# Windows
py -3 scripts/validate_skills.py; if ($?) { py -3 evals/score_ablation.py }; if ($?) { py -3 scripts/trigger_eval.py --runner lexical --check-coverage }; if ($?) { py -3 evals/runners/run_ablation.py --mode verify-only }; if ($?) { py -3 evals/runners/run_ablation.py --mode reference }; if ($?) { py -3 scripts/generate_manifests.py --check }; if ($?) { py -3 scripts/render_harness_matrix.py --check }; if ($?) { py -3 scripts/audit_project.py . }; if ($?) { py -3 skills/security/cicd-and-container-hardening/scripts/audit_pipeline_and_docker.py . }; if ($?) { py -3 -m unittest discover -s tests -q }
```

Use conventional commit messages (e.g., `feat(skills): add <skill-name> skill`, `fix(skills): ...`, `docs: ...`).
