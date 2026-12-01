# Env Config & Monorepo DX Audit Template

```markdown
# Environment Config & Monorepo DX Report

- **Target:** `<config loaders, .env.example, package/module tree, task scripts>`
- **Verification Tool:** `<scripts/check_env_and_cycles.py | Cold Boot Test | Static Review>`

---

## Config Drift & Dependency Cycle Findings (`P0` / `P1`)

| Severity | Location / Key | Defect Class | Observed Evidence | Concrete Remediation |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line or var>` | `<Circular Import / Fail-Late Env / Env Drift / String Bool Trap>` | `<cycle chain or missing var>` | `<deterministic fix>` |

---

## DX & Startup Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Fail-Fast Typed Startup Config Schema | `<status>` | `<single config module + typed booleans/ints>` |
| `.env.example` Parity (Zero Secrets, Complete Keys) | `<status>` | `<env keys matched cleanly>` |
| Acyclic Module / Package Graph (DAG) | `<status>` | `<AST cycle check 0 cycles>` |
| Reproducible Cross-OS Local Bootstrap & Test Targets | `<status>` | `<1-command setup/test check>` |
```
