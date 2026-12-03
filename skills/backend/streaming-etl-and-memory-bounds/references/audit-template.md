# Streaming ETL & Memory Bounds Audit Template

```markdown
# Streaming ETL & Memory Bounds Report

- **Target:** `<import/export routes, CSV/NDJSON parsers, batch workers, HTTP feed pullers>`
- **Memory Target:** `<container RAM limit & O(batch) ceiling>`
- **Verification Tool:** `<scripts/audit_streaming_io.py | Multi-MB Stream + Poison-Row Test | Static Review>`

---

## OOM & Pipeline Integrity Findings (`P0` / `P1`)

| Severity | Location (`file:line`) | Defect Class | Observed Behavior | Concrete Remediation |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Full-File Read / list(csv) / fetchall Export / Uncapped HTTP Pull / All-or-Nothing Tx>` | `<exact evidence>` | `<deterministic streaming fix>` |

---

## Pipeline Resilience Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Constant-Memory `O(chunk)` Import & Export Iteration | `<status>` | `<no .read() / list(reader) / fetchall()>` |
| Streaming Outbound HTTP (`stream=True`, Timeouts, Byte Cap) | `<status>` | `<chunk counter enforcement>` |
| Chunked Idempotent DB Upserts (`500–1000` Rows) + Resume | `<status>` | `<checkpoint + ON CONFLICT>` |
| Poison-Row Isolation & Corruption Threshold Abort | `<status>` | `<row-level error log + max_error_ratio>` |
```
