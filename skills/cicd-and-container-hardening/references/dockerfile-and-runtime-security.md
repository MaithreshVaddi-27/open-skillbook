# Dockerfile & Container Runtime Hardening

## 1. Build-Time Hygiene & Multi-Stage Structure
- **Multi-Stage Separation:** Build binaries/bundles in a `builder` stage (`node`, `golang`, `rust`, `gcc`), then `COPY --from=builder` only compiled artifacts into a minimal runtime (`distroless`, `alpine`, or `bookworm-slim` pinned by version and `@sha256:...` digest when locked).
- **Mandatory `.dockerignore`:** Always exclude `.git`, `.env*`, `*.pem`, `*.key`, `node_modules`, `.venv`, `__pycache__`, `tests`, and local coverage/build artifacts so `COPY . .` never ships credentials into image layers.
- **Never Bake Secrets via `ARG` / `ENV`:** `ARG` values remain visible via `docker history`. Pass runtime secrets at start time via orchestrator secrets, or at build time via BuildKit secret mounts (`RUN --mount=type=secret,id=npmrc ...`), which leave zero secret traces in layers.
- **No Unverified Remote Shell Installers or Remote `ADD`:** Prefer OS package managers (`apt-get`, `apk`) or checksum-verified downloads (`sha256sum -c`) over unverified remote shell piping or remote `ADD URL`.

---

## 2. Non-Root & Runtime Least Privilege
- Create and activate a fixed non-root UID/GID before `ENTRYPOINT`/`CMD`:
  - `USER 10001:10001` (with `chown` applied cleanly to only required app directories).
- Recommended runtime flags (`Docker` / `Compose` / `K8s securityContext`):
  - `--cap-drop=ALL` (`capabilities: { drop: ["ALL"] }`)
  - `--security-opt=no-new-privileges:true` (`allowPrivilegeEscalation: false`)
  - `--read-only` root filesystem with scoped writable `--tmpfs /tmp:rw,noexec,nosuid,size=64m`
  - Explicit CPU & memory limits so leaks cannot DoS co-located services.
- **Clean Signal Shutdown:** Use JSON exec-form `ENTRYPOINT ["./server"]` (never shell-form `CMD ./server`, which hides `SIGTERM` behind `/bin/sh`).
