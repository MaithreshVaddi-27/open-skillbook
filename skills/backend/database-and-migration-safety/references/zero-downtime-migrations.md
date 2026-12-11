# Zero-Downtime Schema Migrations (Expand-Contract)

## 1. Lock Hazard Reference (PostgreSQL Focus)

| Operation | Hazard | Safe Zero-Downtime Pattern |
| :--- | :--- | :--- |
| **`CREATE INDEX idx ON tbl(col)`** | Blocks concurrent `INSERT`/`UPDATE`/`DELETE` | `CREATE INDEX CONCURRENTLY idx ON tbl(col);` *(must run outside transaction block)* |
| **`ALTER TABLE ADD col TYPE NOT NULL`** (no `DEFAULT`) | Fails if rows exist or locks table rewrite | Add nullable first -> batched backfill -> enforce `NOT NULL` cleanly. |
| **`ALTER TABLE ADD CONSTRAINT ... FOREIGN KEY / CHECK`** | Scans whole table blocking writes | `ADD CONSTRAINT ... NOT VALID;` (fast metadata lock) -> `VALIDATE CONSTRAINT ...;` (share-update lock, allows reads/writes). |
| **`ALTER TABLE ALTER COLUMN col TYPE ...`** | Full table rewrite under `ACCESS EXCLUSIVE` | Expand-contract with new column + dual-write + backfill + swap views/code. |
| **`DROP COLUMN` / `DROP TABLE` during code deploy** | Running older app instances crash with missing column | Drop *only* in a follow-up deploy after old app containers are 100% drained. |

---

## 2. 4-Deploy Expand-Contract Playbook (Rename / Split / Type Change)
1. **Deploy 1 (Expand Schema):** Add new nullable column/table + optional triggers or default-null index concurrently.
2. **Deploy 2 (Dual-Write + Batched Backfill):** Drain old-only writers before backfill or synchronize their writes at the database layer. Use bounded, restartable batches with a stable unique cursor. Derive the new value from the current row inside the update, not a stale prefetched value. Measure parity before cutover.
3. **Deploy 3 (Validate + Switch Reads):** Validate the new representation and switch reads. Continue dual writes while any live reader or supported rollback needs current old data. On PostgreSQL 12–17, a validated `CHECK (col IS NOT NULL)` is not native `NOT NULL`; retain it through `ALTER COLUMN ... SET NOT NULL` if the native constraint is required.
4. **Deploy 4 (Contract):** Stop dual writes only after retiring consumers and rollback revisions that depend on current old data. Drop the old column/index only after confirming no remaining references and documenting recovery for accepted writes.

---

## 3. Operational Guardrails
- Always prepend `SET lock_timeout = '2s';` (and appropriate `statement_timeout`) in PostgreSQL DDL sessions so a blocked migration aborts cleanly instead of queuing behind a long query and stalling the entire site's connection pool.
- Separate **DDL migrations** from **large DML data backfills**.
- Production migrations are **forward-only**: once applied, never edit historical migration files; author a new compensating migration.
