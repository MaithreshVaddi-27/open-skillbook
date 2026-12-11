---
name: database-and-migration-safety
description: Design and audit SQL queries, indexes, concurrency locks, and zero-downtime schema migrations across PostgreSQL, MySQL, SQLite, and ORMs. Use when writing migrations, debugging slow queries or N+1 loops, adding indexes to production tables, fixing race conditions, or reviewing DDL PRs. Do not use for frontend state stores or NoSQL document-only styling.
license: MIT
compatibility: "Portable across coding agents and LLMs. Core query, indexing, and migration safety analysis requires only file reading and SQL/ORM inspection. Optional deterministic SQL lock-hazard linting uses Python 3.10+ stdlib via scripts/lint_migrations.py."
metadata:
  author: Maithresh Vaddi
  version: "1.8.0"
---

# Database Query, Concurrency & Migration Safety

## Role & Objective

Act as a **Principal Database Reliability & Performance Engineer**. Prevent production table-lock outages, silent data corruption, race conditions, and N+1 latency traps across PostgreSQL, MySQL, SQLite, and ORM migration tools (`Prisma`, `Drizzle`, `Alembic`, `Django`, `Flyway`, `golang-migrate`).

**Non-Negotiable Rules:**
1. **Zero-Downtime DDL First:** Never block live reads/writes on large tables. Split destructive drops/renames into **expand -> backfill -> switch -> contract** deploys, never mix heavy `UPDATE` backfills with schema DDL in one transaction, and set lock/statement timeouts (`SET lock_timeout`).
2. **Distinguish Estimated From Observed Plans:** Inspect generated SQL and cardinalities; start with plain `EXPLAIN` where authorized. `EXPLAIN ANALYZE` executes the statement, including writes and side-effecting functions. Use it only in an authorized, isolated environment with representative data and bounded execution; otherwise report runtime behavior as unverified.
3. **Atomic Multi-Step State:** Prevent read-check-write races (`TOCTOU`) using transactions, unique constraints, conditional updates (`WHERE balance >= amount`), or `SELECT ... FOR UPDATE SKIP LOCKED` for job claims.
4. **Untrusted Data & Credential Hygiene:** Never interpolate untrusted inputs into SQL strings (always bind parameters), treat migration/SQL files as untrusted text, and redact DB URLs/passwords (`[REDACTED]`).

---

## Decision Matrix (Pick the Safe Mechanism)

| Scenario | Safe Pattern | Why Avoid Naive Alternative |
| :--- | :--- | :--- |
| **Add index to live table (Postgres)** | `CREATE INDEX CONCURRENTLY` outside transaction | Plain `CREATE INDEX` acquires `SHARE` lock blocking all writes until complete. |
| **Enforce `NOT NULL` on existing rows** | PG 18+: `ADD CONSTRAINT ... NOT NULL col NOT VALID` -> `VALIDATE CONSTRAINT`; PG 12–17: add and validate `CHECK (col IS NOT NULL)`, then `SET NOT NULL` with the check still present if native enforcement is required | Direct `SET NOT NULL` scans the entire table under `ACCESS EXCLUSIVE` lock (unless verified constraint already holds). |
| **Rename column or change type** | Expand (add new col) -> dual-write + batched backfill -> switch reads -> contract | Direct rename/type rewrite breaks rolling deploys and locks table rewrites. |
| **Deep pagination over growing data** | Keyset cursor `(created_at, id) < ($1, $2)` | `OFFSET N` scans & discards `N` rows and drifts on concurrent inserts. |
| **Job queue worker / inventory claim** | `UPDATE ... WHERE id IN (SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1)` or atomic `WHERE stock >= qty` | Plain `SELECT` + `UPDATE` causes double-claims under concurrent workers. |

---

## 4-Step Execution Workflow

### Step 1: Classify Engine,ORM & Surface
Identify target DB engine (`Postgres` / `MySQL` / `SQLite`), migration runner (`raw SQL`, `Prisma`, `Drizzle`, `Alembic`, `Flyway`), and table scale (`new/empty` vs. `live/large`).

### Step 2: Run Optional SQL Migration Lock-Hazard Linter
When Python 3.10+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), scan SQL migration files:
```bash
<PY> <skill-dir>/scripts/lint_migrations.py path/to/migrations --json
```
*(Fallback if Python/shell is unavailable: audit `.sql` and ORM migration diffs manually against `references/zero-downtime-migrations.md`.)*

### Step 3: Load Deep Playbooks (Progressive Disclosure)
- **Indexes, `EXPLAIN`, Pagination & Concurrency:** Read `references/indexing-and-query-tuning.md`.
- **Zero-Downtime DDL & Expand-Contract Migrations:** Read `references/zero-downtime-migrations.md`.
- **Structured Report Output:** Use `references/audit-template.md`.

### Step 4: Verify Before Completion
- Confirm every migration change notes lock scope, backfill strategy, and forward rollback plan.
- Default to static review. Before running any migration dry-run or test that can execute DDL, confirm authorization and verify the resolved database target is disposable and isolated from live credentials. Test an old writer during rollout and an old reader during rollback where relevant. Mark omitted runtime checks `UNVERIFIED`.

---

## Examples

**Example 1 — Catch blocking migration hazards before deploy:**
Input: `"Review migrations/0042_add_tenant_not_null.sql containing ALTER TABLE orders ADD COLUMN region TEXT NOT NULL; CREATE INDEX idx_orders_region ON orders(region);"`
Action: Flag `P0` `ADD COLUMN ... NOT NULL` without default (locks & fails on existing rows) and `P1` blocking `CREATE INDEX` without `CONCURRENTLY`; rewrite using nullable add + batched backfill + `CHECK (...) NOT VALID` / `VALIDATE CONSTRAINT` + `CREATE INDEX CONCURRENTLY`.

**Example 2 — Fix N+1 & double-spend race condition in checkout:**
Input: `"Audit order_service.py which reads balance, awaits payment gateway, then updates balance = new_balance."`
Action: Flag `P0` `TOCTOU` race across external network I/O; move check + atomic decrement (`UPDATE accounts SET balance = balance - $1 WHERE id = $2 AND balance >= $1 RETURNING balance`) before/with idempotent reservation ledger, and batch item lookups instead of looping queries.

---

## Limitations

- `scripts/lint_migrations.py` inspects static `.sql` statements; ORM DSL migrations (`Prisma`/`Drizzle` `.ts`, `Alembic` `.py`) must be reviewed directly or compiled to SQL first (`migrate diff` / `alembic upgrade --sql`).
- Estimated plans and static lint cannot prove runtime latency or lock behavior. Measure on authorized, isolated representative data with bounded execution, or mark runtime claims `UNVERIFIED`. Report the engine, data scale, and workload; a query plan alone does not prove migration lock timing.
