# CI/CD Workflows, Supply Chain & OIDC Hardening

## 1. GitHub Actions Critical Controls

| Defect | Risk | Safe Fix |
| :--- | :--- | :--- |
| **`pull_request_target` + PR Checkout** | Fork PR modifies scripts/tests and executes with repo secrets & write token | Use `on: pull_request` (read-only token, no secrets). If secrets are required post-review, trigger `workflow_run` without loading untrusted PR code. |
| **Inline `${{ github.event.* }}` in `run:`** | Attacker-controlled PR title/branch/issue comment injects shell commands | Bind untrusted expression to `env: VAR: ...` and quote `"$VAR"` safely in the shell. |
| **Missing / Over-Broad `permissions:`** | Compromised step can push commits, edit releases, or tamper with workflows | Declare top-level `permissions: contents: read` (or `permissions: {}`) and grant narrow job-level permissions (`pull-requests: write`) only where needed. |
| **Floating Action Tags (`@v4`, `@main`)** | Upstream tag re-pointing injects malicious step into every workflow run | Pin third-party actions to full 40-char commit SHAs (`uses: owner/repo@40-hex-sha # v4`). |
| **Self-Hosted Runners on Public Repos** | Untrusted PR code escapes ephemeral boundary and persists on host | Use GitHub-hosted ephemeral runners for public repos; isolate self-hosted runners strictly to trusted private branches. |

---

## 2. Supply-Chain, Lockfiles & OIDC Federation
- **Enforce Frozen Lockfiles in CI:** Never run bare `npm install`, `pnpm install`, or `pip install -r` ignoring lockfile hashes—run `npm ci`, `pnpm install --frozen-lockfile`, `uv sync --locked`, or `pip install --require-hashes`.
- **Cache Isolation:** Never share writable build caches from untrusted `pull_request` runs into privileged `main` release workflows (cache poisoning bypasses code review).
- **Exact OIDC Subject Claims:** Scope cloud IAM roles (`aws:iam`, GCP WIF, Azure) to exact repository + environment/branch (`repo:owner/service:environment:production`), never org wildcards.
- **GitLab / CircleCI Parity:** Protect masked CI variables on protected branches only; prevent fork pipelines from inheriting deploy tokens or runners.
