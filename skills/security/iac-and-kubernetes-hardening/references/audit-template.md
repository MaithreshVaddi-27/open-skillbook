# IaC & Kubernetes Hardening Audit Template

```markdown
# Infrastructure & Kubernetes Hardening Report

- **Target:** `<.tf / .tofu modules, K8s manifests, Helm charts, docker-compose*.yml>`
- **Mode:** `Audit (Read-Only) | Harden`
- **Verification Tool:** `<scripts/audit_iac.py | terraform plan | kubectl --dry-run=server | Static Review>`

---

## Critical Infrastructure Findings (`P0` / `P1`)

| Severity | Location (`file:line`) | Surface | Observed Misconfiguration | Concrete Remediation |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Terraform / K8s / RBAC / Compose>` | `<exact evidence>` | `<deterministic fix>` |

---

## Hardening Scorecard

| Control Domain | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| State Encryption, Secret Hygiene & `for_each` Keys | `<status>` | `<backend + no committed .tfstate/.tfvars secrets>` |
| Zero `0.0.0.0/0` Admin/DB Ingress & Exposed Compose Ports | `<status>` | `<SG CIDRs + 127.0.0.1/private bindings>` |
| K8s Pod Security Restricted (`runAsNonRoot`, `drop ALL`, `seccomp`) | `<status>` | `<workload securityContext + limits>` |
| No Host Escapes (`privileged`, `hostPath`, `docker.sock`) | `<status>` | `<volume & namespace checks>` |
| Least-Privilege RBAC & Default-Deny `NetworkPolicy` | `<status>` | `<scoped Role + ingress/egress policies>` |
| Immutable Image Tags/Digests (`no :latest`) | `<status>` | `<pinned tag/digest verification>` |
```
