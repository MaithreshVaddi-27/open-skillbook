# Staged Major Upgrades, Peer Resolution & Lockfiles

## 1. The 4-Step Major Upgrade Protocol

1. **Clear Deprecations on Current Major First:** Upgrading directly from `v3.0 -> v4.x` hits removed APIs all at once. Bump to the latest `v3.latest` minor first, turn deprecation warnings into clean fixes, and commit while still green.
2. **One Major Cluster Per Commit:** Separate framework bumps from bundler, ORM, or test-runner bumps so `git bisect` or rollback cleanly isolates any regression.
3. **Never Bypass Peer Dependencies Blindly:** If `--legacy-peer-deps` or `--force` is needed just to install, two libraries disagree on a shared runtime API (`React 18` vs `19`, `Pydantic v1` vs `v2`). Align compatible package versions rather than silencing the mismatch.
4. **Inspect the Lockfile Diff (`--stat`):** Verify the lockfile didn't introduce two incompatible major copies of a stateful singleton (`react`, `zod`, `@opentelemetry/api`) simultaneously.

---

## 2. Reproducible Lockfile Discipline

- **Libraries vs Applications:** Reusable published libraries use compatible lower/upper semver bounds (`^` / `>=,<`) so downstream consumers don't hit dependency hell. Deployable **applications** MUST commit full lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `uv.lock`, `Cargo.lock`) and run frozen installs in CI (`npm ci`, `pnpm install --frozen-lockfile`, `uv sync --locked`).
- Never leave unpinned GitHub `main`/`master` URLs (`git+https://...#main`) in production manifests—pin immutable release tags or commit SHAs if a fork is strictly unavoidable.
