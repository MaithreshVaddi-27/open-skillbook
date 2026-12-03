# Chunked DB Upserts, Checkpointing & Poison-Row Isolation

## 1. Chunked Idempotent Ingestion

1. **Batch Size Sweet Spot (`500–1,000` Rows):** Flush validated records to DB via bulk `INSERT ... ON CONFLICT (...) DO UPDATE` (or parameterized `executemany`) in explicit `500`-row transactions—minimizes lock contention, WAL spikes, and roundtrips cleanly.
2. **Idempotent Resume Cursor:** Track `(job_id, last_committed_byte_offset_or_row_index)` so if worker #1 dies at row 42,500, worker #2 resumes cleanly from 42,500 (and any overlap is harmlessly deduplicated by `ON CONFLICT`).
3. **Never Exceed Memory With Batch Accumulators:** Clear (`batch.clear()`) immediately after flushing each chunk!

---

## 2. Poison-Row Isolation Rules

| Scenario | Wrong Response | Safe Engineering Pattern |
| :--- | :--- | :--- |
| Bad date/number in row #12,400 of 50,000 | Unhandled `ValueError` crashes entire job & rolls back 12,399 valid rows | Validate per-row, append `(row_num, field, reason)` to bounded error file/table, continue valid rows cleanly. |
| 95% of file is corrupted wrong CSV schema | Silently skips 47,500 rows & reports `"Success: 2,500 imported"` | Enforce failure threshold (e.g., fail header check immediately on row 1, or abort job if `error_ratio > 5%` after 100 rows). |
