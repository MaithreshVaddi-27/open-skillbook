# ESR Index Derivation & Dialect Traps

## 1. ESR Rule (Equality → Sort → Range)
Given `WHERE tenant_id = ? AND status = ? AND created_at >= ? ORDER BY priority DESC`:
- Equality columns first: `(tenant_id, status, ...)`
- Sort column next (only if equality columns match): `priority DESC`
- Range column last: `created_at`
- Covering payload columns in `INCLUDE (...)` (PG 11+) so Index-Only Scans avoid heap reads.

## 2. Non-Sargable Predicates
Functions wrapping indexed columns (`LOWER(email) = ?`, `DATE(created_at) = ?`) defeat standard B-tree scans. Rewrite as half-open ranges (`created_at >= '2026-01-01' AND created_at < '2026-01-02'`) or match an expression index.

## 3. Dialect Differences
- **PostgreSQL:** `CREATE INDEX CONCURRENTLY` (outside tx), `INCLUDE`, `DISTINCT ON`, `FILTER (WHERE ...)`, `CREATE STATISTICS`.
- **MySQL 8 InnoDB:** clustered PK (secondary indexes carry PK implicitly), no partial indexes (`WHERE` clause ignored/unsupported on index DDL), `LIMIT offset, count`.
- **SQLite:** `SCAN` vs `SEARCH ... USING INDEX` / `USING COVERING INDEX`; `TEMP B-TREE FOR ORDER BY` signals missing sort column in index.
