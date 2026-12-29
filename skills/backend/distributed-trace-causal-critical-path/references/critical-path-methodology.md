# Causal Critical-Path Methodology

1. **Interval Union for Self-Time:** Sort child `[start, end]` intervals and merge overlaps. `self_ms = max(0, (parent.end - parent.start) - sum(merged_len))`. Never subtract raw sum of parallel children.
2. **Backward Critical-Path Walk:** Start at the root span. At each step, choose the non-async child ending closest to (latest among) the parent's end time that overlaps the tail gap; continue recursively to compute true wall-clock attribution.
3. **Async / Fire-and-Forget Links:** Exclude spans whose end time exceeds the parent's end or carry explicit `async: true` markers from blocking root latency.
