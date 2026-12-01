# Profiling & Benchmark Audit Template

```markdown
# Profiling & Benchmark Report

- **Target:** `<function, service path, commit/revision>`
- **Environment:** `<CPU/OS, runtime version, build mode (release/prod), dataset size>`
- **Profiler / Harness:** `<profiler output + scripts/compare_benchmarks.py>`

---

## Hotspot Profile Summary

- **Top Bottleneck Frame(s):** `<frame name, self/inclusive %, allocation count>`
- **Why Complexity Is Justified:** `<only hotspots > 15–20% or tail-spike drivers modified>`

---

## Statistical Comparison (`Baseline` vs `Candidate`)

| Metric | Baseline (`N=...`) | Candidate (`N=...`) | Delta / Verdict |
| :--- | :---: | :---: | :--- |
| Median (`p50`) | `<val>` | `<val>` | `<speedup x / %>` |
| Tail (`p95` / `p99`) | `<val / val>` | `<val / val>` | `<delta>` |
| Spread (`IQR` / `CV %`) | `<val / %>` | `<val / %>` | `<STABLE | NOISY>` |
| Correctness Equivalence | — | `<tests pass>` | `<PASS | FAIL>` |
```
