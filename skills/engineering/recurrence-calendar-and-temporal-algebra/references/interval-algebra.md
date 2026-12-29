# Half-Open Interval Algebra & Calendar Edge Cases

Always model time spans as **half-open intervals** `[start, end)` (`start` inclusive, `end` exclusive) in normalized UTC instants for elapsed comparisons.

## 1. Core Predicates (Assume `s1 < e1` and `s2 < e2`)

| Relation | Condition | Meaning |
| :--- | :--- | :--- |
| **Invalid / degenerate** | `end <= start` | Reject loudly (or classify zero-length instant separately from spans). |
| **Overlap** | `s1 < e2 and s2 < e1` | Positive-duration intersection (`[max(s1, s2), min(e1, e2))`). |
| **Contiguous (abutting)** | `e1 == s2` or `e2 == s1` | Back-to-back (`09:00–10:00` and `10:00–11:00`) — **NOT** a double-booking! |
| **Gap** | `e1 < s2` (after sort by `start`) | Uncovered span `[e1, s2)`. |
| **Containment** | `s1 <= s2 and e2 <= e1` | Interval 2 lies wholly inside interval 1. |

## 2. Sweep-Line Algorithm (O(N log N))

1. Validate every interval has timezone-aware `start`/`end` and `end > start`.
2. Sort by `(start, end)`.
3. Track running `cur_end` and owning interval ID:
   - If `next.start < cur_end` → report overlap with exact duration `min(cur_end, next.end) - next.start`.
   - If `next.start > cur_end` → report gap `[cur_end, next.start)`.
   - Update `cur_end = max(cur_end, next.end)` (crucial when an earlier interval encloses a shorter later one — comparing only adjacent pairs misses enclosure overlaps!).

## 3. SQL & Constraint Translation

- Closed `BETWEEN` double-counts boundary instants (`10:00:00` matches both slots). Use `start_ts < :q_end AND end_ts > :q_start`.
- In PostgreSQL, enforce non-overlap atomically at write time with `EXCLUDE USING gist (resource_id WITH =, tstzrange(start_ts, end_ts, '[)') WITH &&)` — never rely on a read-then-insert check under `READ COMMITTED`.
