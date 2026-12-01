# Observability, Cardinality & SLO Audit Template

```markdown
# Observability & SLO Audit Report

- **Target:** `<services, logging config, metrics, OTel setup, or alert rules>`
- **Mode:** `Audit (Read-Only) | Harden`
- **Verification Tool:** `<scripts/check_telemetry.py | Static Inspection>`

---

## Critical Privacy & Cardinality Hazards (`P0` / `P1`)

| Severity | Location (`file:line`) | Risk Class | Observed Evidence | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Secret/PII Log Leak / Unbounded Metric Label / Bad Alert>` | `<snippet>` | `<allowlist / normalize / burn-rate rule>` |

---

## Telemetry & SLO Readiness Scorecard

| Check | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Notes |
| :--- | :---: | :--- |
| Secret & PII Allowlist / Redaction in Logs & Spans | `<status>` | `<headers/tokens/body exclusion>` |
| Bounded Metric Label Cardinality (No `user_id`/`request_id`/raw URL) | `<status>` | `<route_template normalization>` |
| Trace-to-Log Correlation (`trace_id` / `span_id` / `traceparent`) | `<status>` | `<HTTP + async queue propagation>` |
| Histogram Buckets Aligned to Latency SLOs | `<status>` | `<exact le boundary match>` |
| Actionable Burn-Rate Alerts + Owner + Runbook + `nodata` | `<status>` | `<dry-run/tested or UNVERIFIED>` |
```
