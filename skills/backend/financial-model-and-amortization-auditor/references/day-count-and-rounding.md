# Day-Count Conventions, APR vs APY & Allocation

## 1. Day-Count Conventions
- **`ACT/360`:** actual calendar days between dates divided by `360` (common in money markets & US commercial loans — higher effective interest than `ACT/365F`!).
- **`ACT/365F`:** actual calendar days divided by fixed `365` (ignores leap-year denominator).
- **`30E/360`:** `(360*(y2-y1) + 30*(m2-m1) + (min(d2,30) - min(d1,30))) / 360`.

## 2. Nominal APR vs Effective APY
- For `m` compounding periods per year: `APY = (1 + APR / m)^m - 1`.

## 3. Hamilton / Largest-Remainder Penny Allocation
1. Compute exact unrounded shares `q_i = total * w_i / sum(w)` in `Decimal`.
2. Floor each share to cents `f_i`.
3. Let `r = total_cents - sum(f_i)`; add `1` cent to the `r` items with the largest fractional remainders `q_i - f_i` (tie-break deterministically).
4. Assert `sum(final_parts) == total` exactly.
