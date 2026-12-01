# Benchmark Validity, Warmup, DCE & Variance Statistics

## 1. Five Validity Rules Every Harness Must Satisfy

1. **Equal Input & Seed Parity:** Run baseline and candidate over the exact same dataset/seed/batch size in alternating or randomized order (`A, B, A, B`) so OS background load or CPU thermal throttling doesn't bias whichever runs second!
2. **Discard Explicit Warmup Runs:** Keep JIT/branch-predictor/cache warmup iterations separate from measured samples.
3. **Retain Output Via Sink:** Combine outputs (`acc ^= hash_val`) and verify assertion correctness after timing finishes so compiler DCE cannot delete the function body.
4. **Account for Allocation + Timer Overhead:** Batch fast (`< 1ms`) operations inside calibrated iterations per sample so clock resolution (`perf_counter` / monotonic clock) doesn't distort measurements.
5. **Measure `p50`, `p95`, `p99`, `IQR` & `CV`:** Never hide bimodal GC spikes behind an arithmetic mean; inspect Coefficient of Variation (`stdev / mean`). When `CV > 15%` on CPU microbenchmarks, tighten isolation/batch size before trusting small deltas.
