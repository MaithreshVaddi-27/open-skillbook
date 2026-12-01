# Algorithmic Complexity, Streaming I/O & Benchmark Discipline

## 1. Silent `O(n^2)` & Memory Traps

| Code Smell | Complexity / Cost | Clean Fix |
| :--- | :--- | :--- |
| `if x in list_of_ids:` inside `for row in rows:` | `O(N * M)` comparisons | Pre-build `seen = set(list_of_ids)` -> `O(N + M)`. |
| Calling `sort()` inside a loop or re-scanning array for min/max per item | `O(N^2 log N)` | Sort or index once outside the loop. |
| Reading entire upload/export (`await file.read()`, `JSON.stringify(huge)`) | `2–5x` file size peak RAM (OOM under concurrency) | Stream chunks/NDJSON/CSV rows incrementally (`yield` / Web Streams / Node `Transform`). |
| `re.compile(...)` / loading heavy model/tokenizer per request | Repeated startup CPU/RAM overhead | Compile/load once at module initialization or app lifespan. |
| `SELECT *` + deserializing unused JSON blobs for list views | Excessive DB network & serialization time | Project only needed columns; push filtering/aggregation into SQL/index. |

---

## 2. Honest Measurement Rule
- Never optimize cold startup config lines at the expense of readability.
- When reporting a performance fix, always state:
  - what was measured (`wall time`, `p95`, `peak RSS`, `query count`),
  - exact input size (`N` rows/requests), and
  - whether verified by actual benchmark/profiler or inferred statically (`UNVERIFIED`).
