# A/B Randomization, Sample Ratio Mismatch & Peeking Guardrails

## 1. Assignment & Entity Consistency

| Mistake | Symptom | Mandatory Fix |
| :--- | :--- | :--- |
| **Non-deterministic `Math.random()`** | Same user sees Control on page 1 and Variant on page 2 | Hash `sha256(f"{experiment_key}:{unit_id}") % 10000` (each experiment uses its own `experiment_key` salt so tests are uncorrelated!). |
| **Unit-of-Randomization Mismatch** | Team seats/B2B org users see mixed pricing/UI within one workspace | Randomize by `org_id` for collaborative/B2B/pricing tests; `user_id` for individual flows; anonymous cookie only when pre-auth. |
| **Logged-Out → Logged-In Stitching Gap** | Anonymous visitor assigned to A, logs in and flips to B | Persist anonymous exposure or split clearly between pre-auth funnel and logged-in identity. |
| **Delayed Exposure / Telemetry Drop** | Variant B fires tracking *after* redirect or heavier bundle | Record exposure immediately at assignment/first trigger point symmetrically across all arms. |

---

## 2. Sample Ratio Mismatch (SRM) — The #1 Silent Experiment Killer

If you configure a `50 / 50` split and observe `10,420` Control vs `9,580` Treatment, intuitive inspection might shrug `"close enough"`, yet Pearson's chi-square statistic is `35.28` (`p = 2.86e-9`)! **Never trust lift metrics when SRM `p < 0.001`**—selection bias, dropped tracking pixels, variant crashes, or bot asymmetry is distorting your denominator.

Always check observed assignment counts against configured weights **before** celebrating uplift (`scripts/check_srm_and_flags.py --expected ... --observed ...`).

---

## 3. Peeking, Power & Guardrail Metrics

1. **Lock Sample Size & Horizon Upfront:** Computing significance daily and stopping `"as soon as p < 0.05"` inflates false positives from `5%` to `25%–40%+`. Commit to a fixed sample/horizon (`>= 1–2` full weekday/weekend cycles) or use sequential testing methods (e.g., always-valid p-values / alpha spending).
2. **Always Pair Primary Metric + Counter-Metrics (Guardrails):** Every conversion/click experiment MUST monitor error rates, latency p95, uninstall/churn/refunds, and revenue margin—never ship a `+2% click` winner that increases checkout errors or refunds.
