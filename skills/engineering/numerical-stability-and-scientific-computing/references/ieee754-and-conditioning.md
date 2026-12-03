# IEEE-754 Conditioning & Stable Reformulations

## Canonical Unstable Formulas -> Exact Rewrites

| Unstable Expression | Failure Regime | Numerically Stable Equivalent |
| :--- | :--- | :--- |
| `log(sum(exp(x)))` / softmax | Overflow above `~709.78` (`float64`) or `~88.7` (`float32`), underflow below `-745` | Shift by `m = max(x)`: `m + log(sum(exp(x - m)))` or `scipy.special.logsumexp` |
| `exp(x) - 1` | Total precision loss for `\|x\| < 1e-16` (`exp(x)` rounds to `1.0`) | `math.expm1(x)` / `np.expm1(x)` |
| `log(1 + x)` | Relative error spikes near `x = 0` (`1 + x` loses mantissa bits) | `math.log1p(x)` / `np.log1p(x)` |
| `sqrt(x*x + y*y)` | Intermediate square overflows `1.8e308` even when true norm fits | `math.hypot(x, y)` / `np.hypot(x, y)` |
| `mean(x**2) - mean(x)**2` | Catastrophic cancellation when `mean(x) >> std(x)` (can even produce negative variance!) | Shifted two-pass (`mean((x - x0)**2) - ...`) or Welford's online update |
| Naive `1 - cos(x)` | Cancellation near `x = 0` | `2 * sin(x / 2)**2` |
| Solving linear system via `inv(A) @ b` | Amplifies condition number error & slower than factorization | Direct solve: `np.linalg.solve(A, b)` (or `lstsq` / QR / SVD for ill-conditioned matrices) |

## Floating-Point Comparison Discipline

- Never rely on `a == b` for floats computed through arithmetic or I/O serialization.
- Calibrate **both** tolerances cleanly: `math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)`:
  - `rel_tol` fails near `0.0` (since `rel_tol * 0 == 0`!). Always pass non-zero `abs_tol` when comparing values that can hit zero.
- Explicitly check `math.isnan(x)` / `np.isfinite(arr).all()` at solver convergence checks—otherwise `while err > tol` exits immediately when `err` becomes `NaN` (`NaN > tol` evaluates to `False`!).
