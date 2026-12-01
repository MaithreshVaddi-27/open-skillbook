# Backend Reliability & Distributed Workflow Audit Template

```markdown
# Backend Resilience & Workflow Audit Report

- **Target:** `<services, workers, queues, cache layers, or webhooks>`
- **Mode:** `Audit (Read-Only) | Design | Harden`
- **Verification Scope:** `<Static Code Review | Failure-Injection Tests>`

---

## Critical Data-Loss & Duplication Risks (`P0` / `P1`)

| Severity | Location (`file:line`) | Risk Class | Observed Defect | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Dual-Write / Non-Idempotent / Missing Timeout / Cache Stampede / Lock Split-Brain>` | `<evidence>` | `<exact pattern>` |

---

## Reliability Controls Scorecard

| Control | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Notes |
| :--- | :---: | :--- |
| Transactional Outbox / Atomic Event Emission | `<status>` | `<dual-write status>` |
| Idempotent Consumer Dedup & State Machine | `<status>` | `<unique constraint / key>` |
| Bounded Exponential Backoff + Jitter + DLQ | `<status>` | `<retryable vs poison errors>` |
| Cache Stampede & Redis `maxmemory-policy` Hygiene | `<status>` | `<singleflight / noeviction split>` |
| Explicit Timeouts, Circuit Breakers & Graceful Drain | `<status>` | `<SIGTERM readiness/pool close>` |
```
