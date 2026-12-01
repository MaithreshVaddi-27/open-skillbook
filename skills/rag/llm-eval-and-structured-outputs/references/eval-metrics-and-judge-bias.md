# Evaluation Architecture, Metrics & LLM-Judge Bias Control

## 1. The 3-Tier Grader Hierarchy

Always grade with the **cheapest, most deterministic signal** first:
1. **Tier 1 — Deterministic Code Graders (Always Preferred):** JSON Schema validation, exact/normalized match, regex patterns, SQL query execution equivalence, unit tests passing on generated code, invariant assertions (`citation_id in retrieved_ids`).
2. **Tier 2 — Reference-Backed Semantic Graders:** Compare model answer against golden reference facts using decomposed binary sub-claims (`claim_1_present: true/false`) rather than holistic vague impressions.
3. **Tier 3 — Pairwise / Rubric LLM Judges (Only When No Deterministic Oracle Exists):** For open-ended prose, tone, or summarization quality.

---

## 2. Preventing Corrupt Evals & Biased Judges

| Trap | Why It Lies | Fix |
| :--- | :--- | :--- |
| **Few-Shot Contamination** | Testing on examples included in the system/developer prompt measures memorization, not generalization | Enforce strict ID/text deduplication between prompt fixtures and eval splits. |
| **Missing Negative / Abstain Cases** | High F1 on answerable prompts hides catastrophic false positives on unanswerable inputs | Reserve `>= 20%` of the suite for missing-info, edge-case, and out-of-scope inputs expecting abstention. |
| **Position Bias (Pairwise A vs B)** | Judges disproportionately favor Candidate A (or B) regardless of quality | Evaluate both `(A, B)` and `(B, A)`; mark flips (`A>B` then `B>A`) as `TIE / UNSTABLE` and log flip rate. |
| **Verbosity Bias** | Judges confuse longer, bullet-heavy answers with accuracy | Penalize unsupported claims explicitly in binary checklists and include concise golden baselines. |
| **Likert Score Averaging (`7.8 -> 8.1`)** | Floating-point 1–10 ratings drift across judge versions and mask regressions | Replace `1–10` scales with anchored binary rubric criteria (`PASS` only if every critical check holds). |

---

## 3. Consistency (`pass@k` vs `pass^k`) & Budget Gates

- **`pass@k`** (probability at least 1 of `k` tries succeeds) measures *capability* (useful for code synthesis with test verification).
- **`pass^k`** (probability **all** `k` runs succeed) measures *production reliability* for autonomous/user-facing flows—a workflow that passes `80%` once (`0.8`) drops to `0.8^3 = 51.2%` across 3 consecutive user runs!
- Every eval comparison must track **Schema Validity %**, **Semantic Pass %**, **Abstain Precision %**, **p95 Latency**, and **Estimated Cost per 1k Requests** side by side.
