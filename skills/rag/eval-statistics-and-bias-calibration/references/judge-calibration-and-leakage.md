# LLM-as-Judge Calibration, Biases & Leakage

## Inter-Rater Agreement & the κ Paradox

- **Cohen's κ** corrects raw agreement `p_o` for chance agreement `p_e`.
- **Prevalence paradox:** When 90% of items are `PASS`, raw agreement can be `85%` while `κ` collapses near `0.0`. Always report **PABAK (`2 * p_o - 1`)** alongside κ — never raw agreement alone.
- **Ordinal scales (e.g., 1–5 rubrics):** Use **Quadratic Weighted Kappa (QWK)** and **Krippendorff's α (interval)** so a 1-vs-5 error penalizes more heavily than 4-vs-5.
- **Minimum calibration sample:** `n >= 30` stratified items labeled by humans before automating judgment; target `κ >= 0.70` (or `QWK >= 0.70`).

## Position Swap & Verbosity Bias

- Evaluate every pairwise comparison in **both** `(A, B)` and `(B, A)` orders. Consistent only when the **same underlying candidate** wins both orders (or both tie). Target `swap_consistency >= 0.90`.
- Track `position_a_win_rate` (ideal `~0.50`) and Pearson `r` between `(len_a - len_b)` and `A_won` (`|r| <= 0.20` target).

## Train / Few-Shot / Eval Leakage

- Run exact normalized matching **and** word 5-gram Jaccard (`>= 0.50` flags near-duplicates).
- Treat any exact or near-duplicate overlap between prompt few-shots/training docs and held-out test splits as a `P0`/`P1` evaluation validity defect.
