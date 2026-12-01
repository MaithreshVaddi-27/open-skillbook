# Conflict Resolution Playbook & Semantic Conflict Defense

## 1. Hunk Resolution Order

1. **Enable `diff3` Context Mental Model:** Inspect **base** (common ancestor), **ours**, and **theirs**—knowing what the original code looked like before either branch touched it immediately exposes whether a line was *added* on Branch A or *deleted* on Branch B.
2. **Preserve Both Invariants:** When Branch A changed validation and Branch B refactored structure, port the validation guard cleanly into the refactored structure rather than dropping either commit.
3. **Never Guess Incompatible Product Changes:** If both branches changed the same constant, business threshold, or error contract in conflicting ways with no clarifying commit note, stop and escalate cleanly instead of guessing.

---

## 2. File-Type Rules

| File Category | Rule |
| :--- | :--- |
| **Lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `uv.lock`, `poetry.lock`, `Cargo.lock`)** | Accept one side cleanly, regenerate using the real package manager, verify test suite + clean lockfile diff. |
| **Auto-Numbered DB Migrations (`0012_*.py`, timestamp collisions)** | Rename/rebase migration sequence cleanly on top of `main`'s latest head so migration DAG has a single linear tip. |
| **Exports / Barrel Indices / Router Tables** | Keep additions from **both** branches in deterministic alphabetical/logical order and audit duplicate route paths. |
