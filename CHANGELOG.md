# Changelog

All notable changes to `open-skillbook` are documented here. Formats follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-01

### Added
- **7 new cross-domain skills** covering major LLM blind spots (`23 -> 30` skills total):
  - `skills/security/file-uploads-and-storage-safety/` + `scripts/audit_upload_paths.py`
  - `skills/backend/realtime-streaming-and-ws/` + `scripts/audit_realtime.py`
  - `skills/engineering/e2e-and-browser-testing/` + `scripts/audit_e2e.py`
  - `skills/rag/llm-eval-and-structured-outputs/` + `scripts/check_eval_suite.py`
  - `skills/backend/feature-flags-and-experimentation/` + `scripts/check_srm_and_flags.py`
  - `skills/engineering/spec-grilling-and-safe-refactor/`
  - `skills/security/iac-and-kubernetes-hardening/` + `scripts/audit_iac.py`
- **Reproducible Skill Benchmark & Trigger Eval Suite** under `evals/` (`cases.jsonl`, `README.md`, `score_ablation.py`) covering every category (`ui-ux`, `web`, `rag`, `backend`, `security`, `engineering`).
- **Release & OSS hygiene:** Added `SECURITY.md`, `CHANGELOG.md`, and CI status badges in `README.md`.
- **Unit verification:** Added `tests/test_tier2_skills.py` and `tests/test_evals_catalog.py`.

### Changed
- Updated `using-skillbook` routing table and `references/skill-routing-map.md` to cover all 30 skills.
- Updated `.claude-plugin/plugin.json` manifest to `1.1.0` registering all 30 skills.
- Hardened regex matching in `audit_e2e.py`, `audit_realtime.py`, and `check_srm_and_flags.py` against nested parentheses and CamelCase identifiers.

## [1.0.0] - 2026-11-30

### Added
- Initial 23-skill portable `open-skillbook` structure across `ui-ux`, `web`, `rag`, `backend`, `security`, and `engineering`, with 14 Python 3.9+ stdlib scripts, `scripts/validate_skills.py`, `AGENTS.md`, `CONTRIBUTING.md`, `.claude-plugin/plugin.json`, and 3-OS GitHub Actions CI.
