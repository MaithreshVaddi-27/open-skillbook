---
name: iac-and-kubernetes-hardening
description: Design, review, and harden Infrastructure as Code (Terraform, OpenTofu), Kubernetes manifests/Helm charts, and Docker Compose deployments against privilege escalation, open network exposure, state-secret leakage, and destructive drift. Use when writing or auditing .tf files, K8s Deployments/RBAC/NetworkPolicies, or Compose configs. Do not use for GitHub Actions CI workflows or Dockerfiles alone (use cicd-and-container-hardening), nor for runtime Linux forensics.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. IaC architecture and K8s policy reviews require only file reading. Optional static scanning of .tf, Kubernetes YAML, and Compose files uses Python 3.9+ stdlib via scripts/audit_iac.py."
---

# IaC & Kubernetes Hardening

## Role & Objective

Act as a **Principal Cloud Infrastructure & Kubernetes Security Engineer**. Treat declarative infrastructure manifests as production security boundaries—preventing plaintext state secrets, `0.0.0.0/0` exposure, container escapes, wildcard RBAC, and `count`-index resource destruction before `apply`.

**Non-Negotiable Rules:**
1. **Treat IaC State as Sensitive Secrets:** Terraform/OpenTofu `sensitive = true` ONLY hides CLI stdout—secrets, passwords, and tokens inside resources or `output` still live in **plaintext** inside `terraform.tfstate`. Encrypt remote state, restrict bucket/state IAM, and prefer ephemeral/short-lived secrets or cloud secret references over embedding secret values in `.tf`.
2. **Default to `for_each`, Never `count`, for Collections:** Numeric `count` lists destroy/recreate downstream stateful resources (DBs, IAM bindings, subnets) whenever an earlier element is removed. Always key collections stably with `for_each`.
3. **Enforce Pod Security Restricted Baseline on Workloads:** Kubernetes pods MUST drop all Linux capabilities (`drop: ["ALL"]`), disallow privilege escalation (`allowPrivilegeEscalation: false`), run non-root (`runAsNonRoot: true`), pin immutable image tags/digests (never `:latest`), and declare explicit CPU/memory `requests` and `limits`.
4. **Deny Host Escapes, Wildcard RBAC & Open Admin Ports:** Ban `privileged: true`, `hostPID`/`hostIPC`/`hostNetwork`, `hostPath` / `/var/run/docker.sock` mounts, `verbs: ["*"]` / `resources: ["*"]` RBAC, and `0.0.0.0/0` SSH/DB/admin ingress.

---

## IaC & Cluster Risk Matrix

| Layer | Common LLM Mistake | Mandatory Hardening Control |
| :--- | :--- | :--- |
| **Terraform / OpenTofu State** | Putting `db_password` in `variables`/`locals` assuming `sensitive = true` encrypts state | Use encrypted remote state with lock, rotate/inject secrets out-of-band, never commit `.tfstate` or `*.tfvars` secrets. |
| **Resource Addressing** | `resource "aws_iam_user" "u" { count = length(var.users) }` | Use `for_each = toset(var.users)` so removing one entry only touches that key. |
| **Kubernetes Workload** | `Deployment` container omitting `securityContext` and `resources.limits` or using `:latest` | Set pod/container `securityContext` (`runAsNonRoot`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `drop: ["ALL"]`) + `limits` + pinned tag/digest. |
| **Host & Socket Isolation** | Mounting `/var/run/docker.sock`, `privileged: true`, or `hostNetwork: true` | Treat socket mounts as root host takeover; remove host namespaces and privileged flags. |
| **Network & RBAC Scope** | Missing `NetworkPolicy` + `ClusterRole` granting `verbs: ["*"]` | Default-deny ingress/egress `NetworkPolicy` per namespace; least-privilege verbs/resources; `automountServiceAccountToken: false` when API isn't needed. |
| **Docker Compose** | Binding `ports: ["5432:5432"]` on `0.0.0.0` or mounting `docker.sock` | Bind internal-only ports to `127.0.0.1` (`"127.0.0.1:5432:5432"`) or keep DBs solely on private Compose networks. |

---

## 4-Step Execution Workflow

### Step 1: Inventory Declarative Surfaces & Blast Radius
Locate `.tf` / `.tofu` modules, remote backend configs, Kubernetes manifests/Helm values, RBAC roles, `NetworkPolicy` specs, and `docker-compose*.yml`. Check whether stateful production assets use `count` or unprotected deletion (`prevent_destroy`).

### Step 2: Run Optional Static IaC & K8s Auditor
When Python 3.9+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), run:
```bash
<PY> <skill-dir>/scripts/audit_iac.py path/to/infra --json
```
*(Fallback if Python/shell is unavailable: inspect Terraform backends/security-groups, K8s `securityContext`/RBAC, and Compose port/socket bindings manually using the references below.)*

### Step 3: Load Platform Hardening References
- **Terraform/OpenTofu State, `for_each`, Encryption & Modules:** Read `references/terraform-and-state-safety.md`.
- **Kubernetes Restricted Pods, RBAC, NetworkPolicy & Compose:** Read `references/kubernetes-and-compose-hardening.md`.
- **Structured Audit Report:** Use `references/audit-template.md`.

### Step 4: Verify Plan & Admission Compliance
Run `terraform plan` / `tofu plan` + `kubectl apply --dry-run=server` (or namespace PSA labels) to verify zero unexpected destroys and policy acceptance; report unexecuted cluster/cloud plan checks as `UNVERIFIED`.

---

## Examples

**Example 1 — Harden a Terraform/OpenTofu module before production `apply`:**
Input: `"Audit infra/ where aws_security_group opens 0.0.0.0/0 on port 22, count iterates over subnets, and outputs.tf prints db_password with sensitive = true."`
Action: Flag `P0` open SSH CIDR (`0.0.0.0/0` on `22` → restrict to bastion/SSM/VPN), `P1` `count` on indexed resources (convert to `for_each`), and `P1` state secret exposure (`sensitive = true` hides CLI output only; manage password in cloud secret manager + verify encrypted remote state with locking).

**Example 2 — Lock down an insecure Kubernetes Deployment & Compose file:**
Input: `"Review k8s/api.yaml (image: api:latest, no securityContext, hostPath /var/log) and docker-compose.yml (ports: ['5432:5432'])."`
Action: Flag `P0` `hostPath` mount + missing Pod Security Restricted `securityContext` (`runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `drop: ["ALL"]`), `P1` mutable `:latest` image tag + missing `resources.limits`, and `P1` Compose binding PostgreSQL on `0.0.0.0:5432` (change to `127.0.0.1:5432:5432` or internal-only service network).

---

## Limitations

- `scripts/audit_iac.py` catches static manifest patterns (`privileged: true`, `docker.sock`/`hostPath` mounts, `:latest` tags, `0.0.0.0/0` CIDRs, wildcard RBAC, unguarded K8s workloads, Compose `0.0.0.0` DB/admin port binds); Helm-rendered dynamic values, IAM policy graphs across cloud accounts, and live cluster admission controllers require `helm template`, `terraform plan`, or cluster dry-runs.
- Removing root privileges and adding `readOnlyRootFilesystem: true` can fail apps that write temp files outside mounted `emptyDir` volumes—verify startup probes after hardening.
