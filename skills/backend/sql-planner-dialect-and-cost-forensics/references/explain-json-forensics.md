# PostgreSQL EXPLAIN JSON Forensics

## 1. Key Node Fields
- `Plan Rows` vs `Actual Rows` (per loop!) — check `max(actual/est, est/actual)`.
- `Actual Loops` — total work is `Actual Total Time * Actual Loops` when repeated under Nested Loop!
- `Shared Hit Blocks` (RAM/buffer cache) vs `Shared Read Blocks` (OS cache/disk).
- `Temp Read Blocks` / `Temp Written Blocks` & `Sort Space Type: "Disk"` — signals memory spill.
- `Heap Fetches` on `Index Only Scan` — high count means visibility map isn't all-visible (`VACUUM` needed).

## 2. Exclusive Self-Time
For node `N` with children `C_i`:
`exclusive_ms = max(0.0, N.ActualTotalTime * N.ActualLoops - sum(C.ActualTotalTime * C.ActualLoops))`.
*(Note: under `Gather`/`Parallel` workers, child loops and wall time can overlap; report as an approximation.)*
