# Richardson Extrapolation, GCI & Convergence Order

## 1. Observed Order of Accuracy
Given 3 uniformly refined grids (`r = 2`, coarse `f_1`, medium `f_2`, fine `f_3`):
- Without exact solution: `p = log2(|f_1 - f_2| / |f_2 - f_3|)` (assuming monotonic convergence).
- With exact solution errors `e_1`, `e_2`: `p = log2(|e_1| / |e_2|)`.

## 2. Roache's Grid Convergence Index (GCI)
- Fine-grid uncertainty estimate (with safety factor `Fs = 1.25` for 3-grid studies):
  `GCI_fine = Fs * |f_3 - f_2| / (r^p - 1)`.
- Always confirm solutions sit inside the **asymptotic range** before quoting GCI.

## 3. Method of Manufactured Solutions (MMS)
Choose a smooth analytic field `u*(x, t)`, plug it into the PDE operator to compute forcing term `f = L(u*)`, run the solver with `f`, and verify observed `p` matches theoretical scheme order across 3+ refinements.
