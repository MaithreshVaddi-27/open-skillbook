# Dependency Minimalism & Runtime Separation

## 1. The `"Adopt vs Write"` Gate

Ask three questions before adding any new dependency:
1. Can standard library (`pathlib`, `urllib`, `Intl`, `crypto`, `structuredClone`) solve this cleanly in `< 25` lines? If yes, **write the small helper**.
2. Does the package pull an oversized transitive tree or native C/Rust build step for a minor utility?
3. Is it actively maintained, permissive-licensed (`MIT`/`Apache-2.0`/`BSD`), and verified on the real registry (never invented from memory)?

---

## 2. Production Runtime vs Dev-Only Hygiene

| Package Role | Belongs In | Never Put In |
| :--- | :--- | :--- |
| App framework, DB driver, runtime schema validator | `dependencies` / `[project].dependencies` | — |
| `pytest`, `unittest` plugins, `jest`, `vitest`, `playwright`, `eslint`, `ruff`, `mypy`, `typescript` | `devDependencies` / `[dependency-groups].dev` | Production runtime dependencies (bloats Docker images and widens CVE exposure!). |
| Shared across both? | Pick ONE canonical section (`dependencies` if imported by app code) | Never duplicate the same package in both `dependencies` and `devDependencies` with conflicting ranges. |
