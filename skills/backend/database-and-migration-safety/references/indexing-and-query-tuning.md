# Indexing, Query Tuning & Concurrency Control

## 1. Reading Estimated and Observed Plans
Start with plain `EXPLAIN` where authorized and label estimates as estimates. `EXPLAIN ANALYZE` executes the statement; use it only against authorized, isolated representative data with execution limits. Do not assume a transaction rollback undoes nontransactional side effects. In an observed plan, inspect these signals in context:
1. **`Seq Scan` on tables > 10k rows:** Missing selective index, non-sargable predicate (`WHERE LOWER(email) = ...` or `WHERE created_at + interval '1 day' > now()`), or implicit type cast mismatch.
2. **`Rows Removed by Filter` much larger than returned rows:** Index only filters first column; build a better composite index.
3. **`Sort Method: external merge Disk` / `Batches > 1`:** Query lacks index supporting `ORDER BY` or hits `work_mem` limit.
4. **`Buffers: shared read` high:** Cold cache or reading wide bloated rows (`SELECT *`) instead of index-only / covering projection.

---

## 2. Composite Index Rule (Equality -> Sort -> Range)
- Put **equality (`=`) columns first** (highest selectivity first unless access pattern differs), then **sort (`ORDER BY`)** / **range (`>`, `<`, `BETWEEN`)** columns last.
  - Query: `WHERE tenant_id = $1 AND status = 'open' ORDER BY created_at DESC LIMIT 25`
  - Index: `CREATE INDEX CONCURRENTLY idx_tickets_tenant_status_created ON tickets (tenant_id, status, created_at DESC);`
- **Partial Indexes:** Narrow hot subsets (`WHERE deleted_at IS NULL` or `WHERE status = 'pending'`) to shrink index RAM footprint and write amplification.
- **Covering Indexes (`INCLUDE`):** Add small projected columns (`INCLUDE (amount_cents)`) for hot index-only scans.
- **FK Indexes:** PostgreSQL does **not** automatically index foreign-key columns—index FKs used in `JOIN`s or parent `DELETE` cascades.

---

## 3. Anti-N+1, Bounded Reads & Atomic Concurrency
- **Eliminate N+1:** Never run queries inside `for` loops—batch via `WHERE id = ANY($1)` / `IN (...)` or a single `JOIN`.
- **Bound Every List Query:** Require explicit `LIMIT` (or keyset cursor `(created_at, id) < ($1, $2)`). Unbounded `SELECT` OOMs workers under growth.
- **Pessimistic / Conditional Atomic Updates:**
  - Prefer single-statement atomic guard:
    `UPDATE wallets SET balance_cents = balance_cents - $1 WHERE user_id = $2 AND balance_cents >= $1 RETURNING balance_cents;`
  - For distributed workers claiming jobs in SQL:
    `SELECT id FROM jobs WHERE status = 'queued' AND run_at <= now() ORDER BY run_at LIMIT 10 FOR UPDATE SKIP LOCKED;`
- **Never Hold DB Locks Across External HTTP/LLM Calls:** Commit reservation/state change *before* calling Stripe/LLM APIs, then reconcile via webhook/idempotent status update.
