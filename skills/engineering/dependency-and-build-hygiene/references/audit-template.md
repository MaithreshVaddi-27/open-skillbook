# Dependency & Build Hygiene Audit Template

```markdown
# Dependency & Build Hygiene Report

- **Target:** `<package.json, pyproject.toml, requirements*.txt, go.mod, Cargo.toml, lockfiles>`
- **Scope:** `New Dependency Review | Major Upgrade Plan | Manifest Audit`
- **Verification Tool:** `<scripts/audit_manifest_deps.py | Frozen Install + Tests | Static Review>`

---

## Manifest & Upgrade Risks (`P0` / `P1`)

| Severity | Manifest (`file:line` / key) | Defect Class | Observed Spec | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path / pkg>` | `<Floating * / latest / Dev Leak / Duplicate / Missing Lockfile>` | `<exact entry>` | `<pinned spec or section move>` |

---

## Build Reproducibility Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Zero Floating (`*` / `latest` / Branch Git URL) Ranges | `<status>` | `<manifest check>` |
| Strict Runtime vs Dev Dependency Separation | `<status>` | `<no test/linter tools in prod deps>` |
| Committed & Synchronized Lockfiles (Frozen Install) | `<status>` | `<lockfile verification>` |
| Minimal Dependency Footprint (Stdlib Preferred) | `<status>` | `<justification for new packages>` |
| Post-Upgrade Build, Deprecation & Test Suite Clean | `<status>` | `<executed command or UNVERIFIED>` |
```
