# Frontend State & Data Fetching Audit Template

```markdown
# Frontend State & Data Fetching Report

- **Target:** `<components, hooks, stores, SSR entrypoints, mutation handlers>`
- **Framework:** `<React / Next.js / Vue / Svelte / SPA>`
- **Verification Tool:** `<scripts/audit_frontend_state.py | Hydration/Network Test | Static Review>`

---

## State & Race Findings (`P0` / `P1`)

| Severity | Location (`file:line`) | Defect Class | Observed Behavior | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Fetch Race / SSR Hydration / Waterfall / Missing Rollback / Index Key>` | `<exact evidence>` | `<deterministic fix>` |

---

## Architecture & Resilience Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Server vs. Client State Boundary (No Split-Brain Mirrors) | `<status>` | `<cache ownership>` |
| `AbortController` / Query Cancellation on Fast Input | `<status>` | `<cleanup + AbortError guard>` |
| Deterministic SSR Render (Zero Hydration Warnings) | `<status>` | `<window/localStorage/date guards>` |
| Parallel Data Loading (No Request Waterfalls) | `<status>` | `<Promise.all / route loaders>` |
| Overlapping Optimistic Writes & Retry Safety | `<status>` | `<shared entries, rollback strategy, A fails after B succeeds, B survives refetch, unknown outcome handling>` |
```
