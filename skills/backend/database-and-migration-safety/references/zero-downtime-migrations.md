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
2. **Deploy 2 (Dual-Write + Batched Backfill):** App writes both old and new columns; backfill existing rows in bounded chunks (`1,000–5,000` rows per batch + small pause, never one massive `UPDATE tbl SET new = old`!).
3. **Deploy 3 (Validate + Switch Reads):** Enforce `CHECK (...) NOT VALID` (or native `NOT NULL ... NOT VALID` on PG 18+) -> `VALIDATE CONSTRAINT`, read from new column, stop writing old column (drop old `NOT NULL` if still present).
4. **Deploy 4 (Contract):** Safely drop old column/index once no live code or rollback revision references it.

---

## 3. Operational Guardrails
- Always prepend `SET lock_timeout = '2s';` (and appropriate `statement_timeout`) in PostgreSQL DDL sessions so a blocked migration aborts cleanly instead of queuing behind a long query and stalling the entire site's connection pool.
- Separate **DDL migrations** from **large DML data backfills**.
- Production migrations are **forward-only**: once applied, never edit historical migration files; author a new compensating migration.
