# Cloud FinOps & Cost Guardrails Audit Report

**Target:** `<path, Terraform module, or K8s manifests>`
**Mode:** `Script (`audit_finops_iac.py`)` | `Manual IaC Inspection`

## Spend-Surface Inventory

| Surface | Cost Driver / Risk | Bounded & Tagged? | Guardrail Action |
| :--- | :--- | :--- | :--- |
| **Compute & Autoscaling** | `<ASG / HPA / Serverless caps>` | `Yes / No` | `<Add max_size / maxReplicas>` |
| **Network & Egress** | `<NAT Gateway / Cross-AZ / Endpoints>` | `Yes / No` | `<Add S3/DynamoDB Gateway Endpoint>` |
| **Storage & Logs** | `<gp2 / S3 multipart / CW retention>` | `Yes / No` | `<Switch gp3 / lifecycle / retention_in_days>` |
| **Attribution & Budgets** | `<default_tags / anomaly budget alerts>` | `Yes / No` | `<Add provider default_tags + budgets>` |

## Findings

| Severity | Rule / Hazard | Location | Remediation |
| :--- | :--- | :--- | :--- |
| `P0` / `P1` | `<rule-id>` | `<file:line>` | `<concrete Terraform / K8s patch>` |

## Verification

- Auditor command (`<PY> <skill-dir>/scripts/audit_finops_iac.py <target> --json`): `<exit code & count | UNVERIFIED>`
- Dry-run / `terraform plan` review before apply: `<PASS / UNVERIFIED>`
