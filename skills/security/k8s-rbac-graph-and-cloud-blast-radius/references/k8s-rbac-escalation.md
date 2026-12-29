# Kubernetes RBAC Privilege Escalation & Graph Checks

## 1. Two-Pass Graph Resolution (Never Single-Pass!)

Kubernetes manifest arrays and multi-document YAML files may list `RoleBinding` / `ClusterRoleBinding` **before** the referenced `Role` / `ClusterRole`. Always:
1. Pass 1: index every `Role`/`ClusterRole` (plus built-in `cluster-admin`, `system:masters`) and classify dangerous privileges.
2. Pass 2: resolve every `RoleBinding` and `ClusterRoleBinding` back to its `subjects` (`User`, `Group`, `ServiceAccount`). Remember: a `RoleBinding` referencing a `ClusterRole` grants those permissions **within the binding's namespace**, which still enables namespace-admin takeover (secrets, `pods/exec`, token minting).

## 2. Direct & Indirect Escalation Primitives

| Verb / Resource | Escalation Path | Blast Radius |
| :--- | :--- | :--- |
| `escalate` on `roles`/`clusterroles` | Patch/update a role with permissions the caller does not possess | Namespace or cluster-admin |
| `bind` on `roles`/`clusterroles` | Bind an existing privileged role (e.g. `cluster-admin`) to self | Cluster-admin |
| `impersonate` on `users`/`groups`/`serviceaccounts` | Act as `system:masters` or any privileged identity | Cluster-admin |
| `create` on `pods`/`deployments`/`daemonsets` (`""`/`apps`) | Schedule a pod mounting node `hostPath` or referencing a high-priv `serviceAccountName` | Node root / secret harvest (unless restricted by Pod Security Admission) |
| `create` / `get` on `pods/exec` or `pods/attach` | Exec into running pods to steal mounted tokens & env secrets | Namespace/cluster creds |
| `create` on `serviceaccounts/token` | Mint bound bearer tokens for arbitrary ServiceAccounts via TokenRequest API | Impersonate any SA in scope |
| `list` / `watch` on `secrets` without `resourceNames` | Exfiltrate all credentials in scope without guessing names | Full credential leak |

## 3. Minimal-Cut Remediation

- Replace `ClusterRoleBinding` with namespaced `RoleBinding` whenever cluster-wide scope is unnecessary.
- Drop `bind`, `escalate`, `impersonate`, and wildcard `*` verbs/resources from CI and workload ServiceAccounts.
- Enforce Kubernetes **Restricted** Pod Security Admission on namespaces where workloads can create pods.
- Restrict `secrets` reads to explicit `resourceNames` (or prefer projected CSI secret volumes over API-server secret lists).
- Note: `trace_rbac_escalation.py` accepts JSON (`kubectl get ... -o json`); convert YAML manifests explicitly before scanning, and report uninspected admission webhooks (`Kyverno`/`OPA`) as `UNVERIFIED`.
