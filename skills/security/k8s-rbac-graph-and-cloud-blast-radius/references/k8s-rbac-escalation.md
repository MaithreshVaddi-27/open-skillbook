# Kubernetes RBAC Privilege Escalation

## 1. Dangerous Verbs (Direct & Indirect `cluster-admin`)
- **`escalate`:** lets a principal update/patch a Role/ClusterRole with permissions it does not hold.
- **`bind`:** lets a principal bind *any* existing Role/ClusterRole (including `cluster-admin`) to itself.
- **`impersonate`:** lets a principal act as `system:masters` or any privileged ServiceAccount/user.
- **`pods/exec` & `pods/attach`:** yields code execution inside privileged or secret-holding pods in that namespace.
- **`serviceaccounts/token` (`create`):** mints bearer tokens for other ServiceAccounts (TokenRequest API).
- **`secrets` (`list`/`watch`):** exposes all namespace/cluster credentials without knowing names.

## 2. Minimal Fix Pattern
- Prefer `Role` + `RoleBinding` (namespaced) over `ClusterRoleBinding`.
- Always constrain `secrets`/`configmaps` via `resourceNames` where possible.
