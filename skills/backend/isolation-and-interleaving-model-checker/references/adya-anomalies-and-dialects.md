# Adya Isolation Anomalies & Engine Dialect Semantics

## Direct Serialization Graph (DSG) Edges

- **`wr` (read-dependency):** Transaction `T2` reads a version written by `T1` (`T1 → T2`).
- **`ww` (write-dependency):** Transaction `T2` overwrites a version written by `T1` (`T1 → T2`).
- **`rw` (anti-dependency):** Transaction `T1` reads version `x_i` (or predicate set), and `T2` later writes/inserts `x_j` (`j > i`) that would have changed `T1`'s read (`T1 → T2`).

## Anomaly Classes

| Code | Definition | Real-World Bug |
| :--- | :--- | :--- |
| **G0 (Dirty Write)** | Cycle of `ww` edges only | Interleaved updates corrupt multi-column invariants (e.g., `A` writes `col1`, `B` writes `col1`, `B` writes `col2`, `A` writes `col2`). |
| **G1a (Aborted Read)** | Reads write from an aborted transaction | Money credited from a rolled-back transfer. |
| **G1b (Intermediate Read)** | Reads non-final write of another transaction | Sees temporary negative balance mid-transfer. |
| **G1c (Circular Info Flow)** | Cycle of `wr`/`ww` edges | Snapshot inconsistency (`T1` sees `T2`'s transfer half, `T2` sees `T1`'s). |
| **G2-item (Write Skew)** | Cycle containing ≥1 item `rw` edge | Disjoint-row invariant violation (on-call doctors, double-spend across checking+savings). |
| **G2 (Phantom / Predicate Skew)** | Cycle containing ≥1 predicate `rw-pred` edge | Two concurrent `COUNT(*)` / `EXISTS` checks both pass and insert conflicting rows. |

## Dialect Gotchas

- **PostgreSQL 16–18:**
  - `READ COMMITTED` re-evaluates `WHERE` on locked rows (EvalPlanQual), **not** across arbitrary multi-statement snapshots.
  - `REPEATABLE READ` is Snapshot Isolation: allows `G2-item` write skew.
  - `SERIALIZABLE` uses SSI (`rw` conflict tracking). Aborts return SQLSTATE `40001` — retry loops MUST cap attempts, add jitter, and keep non-DB side effects outside the transaction.
  - `SELECT ... FOR UPDATE` locks existing rows only; zero matching rows lock **nothing**.
- **MySQL 8 InnoDB:**
  - `REPEATABLE READ` uses next-key/gap locks on locking reads (`FOR UPDATE`/`FOR SHARE`). Two transactions locking disjoint non-existent ranges then inserting both deadlock (`1213`).
  - Plain `SELECT` inside `REPEATABLE READ` uses MVCC snapshot and **permits write skew**.
- **SQLite WAL:**
  - Only one writer exists at a time, eliminating write skew between committed writes.
  - Starting with `BEGIN` (`DEFERRED`), reading, then upgrading to `INSERT`/`UPDATE`/`DELETE` fails immediately with `SQLITE_BUSY` **even when `busy_timeout` is set**. Always use `BEGIN IMMEDIATE` for read-modify-write transactions.
