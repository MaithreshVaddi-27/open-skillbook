# Causal Critical-Path Methodology

In distributed traces with parallel fan-out, **summing child durations double-counts concurrency** and misidentifies the bottleneck.

## 1. Exclusive Self-Time (Interval Union, Never Raw Sum)

Given parent `[p_start, p_end]` and blocking children `[c_i.start, c_i.end]`:
1. Clamp each child to `[p_start, p_end]` (ignoring invalid clock-skew spans or flagging them first).
2. Sort child intervals by `start` and merge overlapping intervals into disjoint segments `M = [(a_1, b_1), ...]`.
3. Compute `child_union_ms = sum(b - a for a, b in M)`.
4. Compute `self_ms = max(0.0, (p_end - p_start) - child_union_ms)`.

If parent is `100ms` and runs 5 parallel `80ms` RPCs (`[10, 90]`), raw subtraction gives `-300ms`; interval union gives `child_union = 80ms`, `self_ms = 20ms`.

## 2. Backward Critical-Path Walk (Happens-Before)

1. Start at the root span `s`. Record `[s.start, s.end]`.
2. Exclude async / fire-and-forget links (`async: true`, message-queue consumer spans decoupled from HTTP response, or spans ending strictly after `s.end`).
3. Sort eligible direct children by `end` descending.
4. Starting from `cursor = s.end`:
   - Pick the latest-ending child `c` whose `end <= cursor` (and `start < cursor` — no pure orphan overlap).
   - Attribute the gap `(c.end, cursor)` to `s`'s own **self-work or wait/scheduling gap**.
   - Recurse into `c` along `[c.start, c.end]`.
   - Advance `cursor = c.start` and repeat until `cursor <= s.start`.
5. Attribute remaining `[s.start, cursor]` to `s`'s **pre-call self-work / queue delay**.

## 3. Baseline vs Incident Cohort Comparison

Single traces show anecdotes; compare `p95` incident traces against `p50`/`p95` baseline traces broken down by `(critical_path_service:operation)` into four buckets:
- **Self-work regression:** CPU saturation, GC pauses, lock contention inside the service.
- **Sync wait regression:** downstream RPC/DB slowdown on the critical path.
- **Queue / gap regression:** threadpool exhaustion, event-loop stalls, connection-pool wait (`parent.start → first_child.start` gap).
- **Retry / amplification overhead:** repeated failing sibling calls inflating tail latency.
