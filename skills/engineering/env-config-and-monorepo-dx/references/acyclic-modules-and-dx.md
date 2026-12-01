# Acyclic Modules, Monorepo Boundaries & Local DX

## 1. Keeping Dependency Graphs Strictly Acyclic (DAG)

Circular dependencies (`A -> B -> A`) cause partial-module initialization (`ImportError` / `undefined` exported symbols at runtime), non-deterministic test import order bugs, and bundler bloat:

| Root Cause | Fix Pattern |
| :--- | :--- |
| **Models & Services Mutually Import** | Models/schemas sit at a pure lower layer and NEVER import service/controller layers. |
| **Shared Utilities Scattered Across Features** | Move shared types, error classes, and constants into a leaf `core/` or `contracts/` package. |
| **Two Services Call Each Other Directly** | Extract orchestration into a coordinator above both, or emit decoupled events/callbacks cleanly. |
| **Monorepo Barrel (`index.ts`) Re-Export Cycles** | Import concrete leaf files inside packages (`../orders/types`) instead of cycling through root `../orders/index`. |

---

## 2. Reproducible DX Standards

- **Zero Machine-Specific Assumptions:** Never assume global `pytest`, `/opt/homebrew/...`, or GNU-only `sed -i ''` quirks. Invoke local toolchain wrappers (`python3 -m ...`, `./node_modules/.bin/...`, `uv run`) via standard scripts.
- **Idempotent Seed & Reset Commands:** Provide deterministic local setup/seed commands safe to re-run repeatedly without crashing on `"already exists"`.
