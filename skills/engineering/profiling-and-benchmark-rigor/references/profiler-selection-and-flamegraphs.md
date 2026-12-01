# Profiler Selection & Reading Flamegraphs

## 1. Matching Profiler to Symptom

| Symptom | Wrong Tool | Right Profiler |
| :--- | :--- | :--- |
| High CPU %, slow transform | Wall-clock `time.time()` wrapper | Sampling CPU profiler (`py-spy`, `cProfile`, `pprof`, `perf`, V8 `--prof`) -> Flamegraph width = CPU time. |
| Low CPU %, slow endpoint (`p99` spikes) | CPU-only profiler (misses `sleep`/locks/network!) | Off-CPU / tracing profiler (OpenTelemetry spans, mutex contention, async task monitors). |
| Sawtooth latency / RSS climbing | Guessing micro-loops | Allocation / heap snapshot diff (`tracemalloc`, Go `pprof allocs`, Chrome heap snapshot) across N requests. |

---

## 2. Flamegraph Reading Rules

- **Width = Cost (`not` height):** Tall stacks aren't slow if they are narrow; look for **wide plateaus** at the top of stacks (`self time`) or wide parent callers repeating identical work (`inclusive time`).
- **Verify Equal Work Per Call:** Before rewriting an expensive `serialize()` function, check *how many times* it was called (`N+1` redundant calls often dominate single-call cost!).
