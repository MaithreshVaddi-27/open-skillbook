# Amortization Reconciliation & XIRR

## 1. Amortization Schedule
- Period payment `PMT = P * r / (1 - (1 + r)^-n)` quantized to cents.
- On the final period `n`, set `principal_n = remaining_balance` so ending balance equals **`0.00` exact** (zero balloon penny drift!).

## 2. XIRR & Descartes' Rule of Signs
- XIRR solves `sum(cf_i / (1 + rate)^((d_i - d_0)/365)) == 0`.
- Count sign changes among non-zero chronological cashflows. If `sign_changes > 1`, multiple real IRRs may exist (e.g., `[-100, 230, -132]` has roots at `10%` and `20%`!) — warn explicitly and report NPV / MIRR instead.
