# Arrays, Reduction Precision, PRNGs & Dimensional Units

## NumPy / Scientific Array Pitfalls

1. **Silent `float32` Accumulation Drift:** Summing `10^6` `float32` numbers loses low-order digits once partial sum exceeds `~10^7` (`2^24`). Always pass `dtype=np.float64` on `.sum()`, `.mean()`, `.cumsum()`, and `.var()` over `float32` arrays (or use `math.fsum` in pure Python).
2. **Slices Are Views, Not Copies:** Basic slicing (`sub = arr[:, 0]`) shares memory with `arr`. Mutating `sub += 1` silently mutates `arr` too. Call `.copy()` explicitly before mutating a sub-array slice, and assert explicit trailing shapes (`if b.ndim == 1: b = b[:, None]`) instead of relying on implicit `(N,) + (N, 1)` broadcasting to `(N, N)`.
3. **Isolate Random Number Generators:** Calling global `random.seed(s)` or `np.random.seed(s)` couples unrelated modules and breaks parallel tests. Pass explicit `rng = np.random.default_rng(seed)` or `rng = random.Random(seed)` objects through function signatures.

## Physical Unit & Temperature Hygiene

- **Preserve units until serialization boundaries:** Never pass bare floats through multi-module physics/engineering pipelines (`distance`, `pressure`) when mixing `mm`/`m` or `psi`/`Pa` is possible.
- **Always name units explicitly when stripping quantities:** Prefer `distance_m = length.m_as("m")` or `speed_mps` over bare `.magnitude` (which depends silently on whatever unit the upstream caller attached).
- **Offset temperature delta distinction:** Never add an interval (`+5 degC` delta) to an offset scale (`20 degC`)—convert temperature steps cleanly using `delta_degC` or absolute Kelvin (`K`) before multiplying ratios.
