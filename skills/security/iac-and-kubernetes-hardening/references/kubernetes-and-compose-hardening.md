# Kubernetes Restricted Pods, RBAC, NetworkPolicy & Compose

## 1. Kubernetes Pod Security Restricted Baseline

Note: `PodSecurityPolicy` (PSP) was removed in Kubernetes 1.25—use **Pod Security Admission (PSA)** namespace labels (`pod-security.kubernetes.io/enforce: restricted`) plus explicit manifest `securityContext` fields:

```yaml
spec:
  automountServiceAccountToken: false  # Set true ONLY if pod explicitly calls K8s API
  securityContext:
    runAsNonRoot: true
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: app
      image: ghcr.io/org/app:v1.4.2@sha256:...
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: ["ALL"]
      resources:
        requests: { cpu: "100m", memory: "128Mi" }
        limits:   { cpu: "500m", memory: "512Mi" }
```

### Hard Bans on Workloads & RBAC
- **Never allow in app workloads:** `privileged: true`, `hostPID: true`, `hostIPC: true`, `hostNetwork: true`, `hostPath` volumes, or mounting `/var/run/docker.sock` (all allow trivial node escape).
- **No Wildcard RBAC:** Ban `verbs: ["*"]`, `resources: ["*"]`, `apiGroups: ["*"]`, and binding `cluster-admin` to application `ServiceAccount`s. Prefer namespace-scoped `Role` + `RoleBinding`.
- **Default-Deny `NetworkPolicy`:** Enforce explicit ingress/egress `NetworkPolicy` per namespace so a compromised frontend pod cannot connect directly to internal databases or cluster metadata (`169.254.169.254`).

---

## 2. Docker Compose Hardening

- **Never Bind Internal Datastores to `0.0.0.0`:** Writing `ports: ["5432:5432"]` or `["6379:6379"]` exposes Postgres/Redis on all host network interfaces (bypassing `ufw` on many Docker Linux hosts via `iptables` DNAT!). Use `ports: ["127.0.0.1:5432:5432"]` for local dev tools or omit `ports:` entirely so only services on the private Compose network reach it.
- **No `privileged: true` or `docker.sock` Mounts in App Containers:** Use narrow rootless sidecars or API proxies instead of passing host root control into web containers.
