# LLM Eval & Structured Output Audit Template

```markdown
# LLM Eval & Structured Output Report

- **Target:** `<schema definitions, prompt templates, eval dataset, judge config>`
- **Mode:** `Design | Audit | Upgrade Gate`
- **Verification Tool:** `<scripts/check_eval_suite.py | Eval Run Logs | Static Review>`

---

## Eval & Schema Findings (`P0` / `P1`)

| Severity | Area | Finding / Defect | Measured Impact | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<Schema / Leakage / Judge Bias / Refusal / Consistency>` | `<exact evidence>` | `<flip rate, leakage count, error mode>` | `<deterministic fix>` |

---

## Release Gate Metrics (`Baseline` vs `Candidate`)

| Metric | Baseline | Candidate | Threshold / Gate | Status (`PASS | FAIL | UNVERIFIED`) |
| :--- | :---: | :---: | :--- | :---: |
| Schema Validity Rate | `<pct>` | `<pct>` | `>= 99.5%` | `<status>` |
| Semantic / Golden Pass Rate | `<pct>` | `<pct>` | `<threshold>` | `<status>` |
| Negative / Abstain Accuracy | `<pct>` | `<pct>` | `<threshold>` | `<status>` |
| Judge Swap Consistency | `<pct>` | `<pct>` | `>= 90%` (if judge used) | `<status>` |
| `pass^k` Reliability (`k=3`) | `<pct>` | `<pct>` | `<threshold>` | `<status>` |
| p95 Latency & Cost / 1k Req | `<ms / $>` | `<ms / $>` | `<budget cap>` | `<status>` |
```
