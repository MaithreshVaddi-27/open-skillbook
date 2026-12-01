# CI/CD & Container Hardening Audit Template

```markdown
# CI/CD, Supply Chain & Container Audit Report

- **Target:** `<workflows, Dockerfiles, .dockerignore, lockfiles>`
- **Mode:** `Audit (Read-Only) | Harden`
- **Verification Tool:** `<scripts/audit_pipeline_and_docker.py | Manual Review>`

---

## Critical Supply-Chain & RCE Hazards (`P0` / `P1`)

| Severity | Location (`file:line`) | Risk Class | Observed Evidence | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Pwn Request / Shell Injection / Baked Secret / Root Container / Floating Pin>` | `<snippet>` | `<pinned / least-privilege fix>` |

---

## Pipeline & Container Scorecard

| Control | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Notes |
| :--- | :---: | :--- |
| Safe Fork Triggers & Explicit Minimal `permissions` | `<status>` | `<pull_request vs pull_request_target>` |
| Untrusted Context Variables Isolated in `env:` | `<status>` | `<zero inline event expressions in run:>` |
| Third-Party Actions Pinned to 40-Char SHA & Frozen Lockfiles | `<status>` | `<actions + package lockfiles>` |
| Multi-Stage Dockerfile + `.dockerignore` + Zero Layer Secrets | `<status>` | `<no build-arg or env secret>` |
| Pinned Base Digest & Non-Root Exec-Form Runtime (`USER`) | `<status>` | `<caps/read-only/SIGTERM notes>` |
```
