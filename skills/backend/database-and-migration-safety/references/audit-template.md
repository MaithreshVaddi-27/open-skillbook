# Database & Migration Safety Audit Template

```markdown
# Database Query, Concurrency & Migration Audit

- **Target:** `<migrations, queries, ORM models, or services>`
- **Engine / Tooling:** `<PostgreSQL | MySQL | SQLite / Prisma | Drizzle | Alembic | SQL>`
- **Verification Mode:** `<scripts/lint_migrations.py | EXPLAIN Plan | Static Review>`

---

## Critical Lock, Data-Loss & Concurrency Hazards (`P0` / `P1`)

| Severity | Location (`file:line`) | Hazard Class | Evidence | Safe Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Lock Hazard / Race TOCTOU / N+1 / Unbounded Query>` | `<SQL/code>` | `<exact safe pattern>` |

---

## Schema & Query Scorecard

| Check | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Notes |
| :--- | :---: | :--- |
| Concurrent / Non-Blocking Indexes & Constraints | `<status>` | `<lock_timeout, CONCURRENTLY, NOT VALID>` |
| Expand-Contract Compatibility (No Mid-Rollout Breaks) | `<status>` | `<dual-write / backfill split>` |
| Parameterized Queries & Bound Pagination (`LIMIT`/Keyset) | `<status>` | `<cursor vs offset>` |
| Atomic Transactions / No Locks Over Network I/O | `<status>` | `<SKIP LOCKED / conditional update>` |
| Estimated Query Plan | `<status>` | `<engine, estimates, assumptions; no runtime claim>` |
| Observed Query or Lock Behavior | `<status>` | `<authorized isolated environment, data scale, execution limits and actual measurements; otherwise UNVERIFIED>` |
```
