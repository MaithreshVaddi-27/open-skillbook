# Performance & Concurrency Audit Template

```markdown
# Performance & Concurrency Audit Report

- **Target:** `<handlers, workers, loops, streams, or pool configs>`
- **Mode:** `Audit (Read-Only) | Optimize`
- **Verification Tool:** `<scripts/audit_perf_hazards.py | Profiler / Benchmark | Static Review>`

---

## Critical Latency, Blocking & OOM Risks (`P0` / `P1`)

| Severity | Location (`file:line`) | Hazard Class | Observed Defect | Fix & Complexity Impact |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Event-Loop Block / Unbounded Fan-Out / Per-Req Pool / O(n^2) / Full Buffer>` | `<evidence>` | `<exact bounded/async/streaming fix>` |

---

## Benchmark & Runtime Verification Scope

| Check | Status (`PASS | FAIL | UNVERIFIED`) | Observed Metric (`N`, `p95`, `RAM`) |
| :--- | :---: | :--- |
| Async Handlers Free of Sync I/O & `sleep()` | `<status>` | `<paths audited>` |
| Concurrency Limits & Shared Pool Bounds Set | `<status>` | `<max_in_flight / pool size>` |
| Large Inputs Streamed / Linear Complexity | `<status>` | `<O(n) / peak RAM>` |
| Before/After Benchmark Executed | `<status>` | `<exact command + timings or UNVERIFIED>` |
```
