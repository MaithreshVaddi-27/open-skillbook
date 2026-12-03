# Security Policy

## Supported Versions

Only the latest release on the `main` branch of `open-skillbook` receives security fixes and rule updates.

| Version | Supported |
| :--- | :---: |
| `1.x` (`main` latest release) | Yes |
| Earlier snapshots | No |

## Scope

Security reports apply primarily to:
- Standard-library helper scripts under `skills/*/*/scripts/*.py` and `scripts/` (e.g., SSRF validation in `preflight_probe.py`, path/symlink handling, ReDoS prevention in `audit_regex_and_parsing.py`, command-argument safety).
- Repository automation in `.github/workflows/validate.yml`, `scripts/validate_skills.py`, and `scripts/audit_project.py`.
- Skill instructions under `skills/*/*/SKILL.md` and `references/` that give insecure or misleading security guidance.

## Reporting a Vulnerability

Please report security vulnerabilities privately via **GitHub Private Vulnerability Reporting** on `MaithreshVaddi-27/open-skillbook` (`Security` -> `Advisories` -> `Report a vulnerability`) rather than opening a public issue before a fix is ready.

Include:
1. Affected file path or script and commit/version.
2. Minimal reproduction steps or safe proof-of-concept.
3. Expected behavior and security impact.

Maintainers aim to acknowledge valid reports within 72 hours and publish fixes promptly with credit (unless anonymity is requested).
