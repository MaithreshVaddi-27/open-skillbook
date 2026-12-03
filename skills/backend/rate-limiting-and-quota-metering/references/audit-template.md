# Rate Limiting & Quota Metering Audit Template

```markdown
# Rate Limiting & Quota Metering Audit Report

- **Target:** `<middleware, proxy IP extractor, Redis/Lua limiter, quota/wallet handler, 429 builders>`
- **Mode:** `Design | Concurrency & Abuse Audit`
- **Verification Tool:** `<scripts/audit_rate_limits.py | Parallel Burst Test | Static Review>`

---

## Abuse & Concurrency Findings (`P0` / `P1`)

| Severity | Location (`file:line`) | Defect Class | Observed Evidence | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Spoofable XFF / Quota Race / Per-Worker Dict / Missing Retry-After / Wrong Fail Mode>` | `<exact evidence>` | `<deterministic fix>` |

---

## Control Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Algorithm Fit (Sliding Window / Token Bucket / Concurrency Cap) | `<status>` | `<no 2x fixed-window leaks>` |
| Spoof-Proof Client Key (`Rightmost Trusted Hop` + `tenant_id`) | `<status>` | `<proxy hop config>` |
| Pre-Hash / Pre-LLM Enforcement + `Retry-After` on `429` | `<status>` | `<middleware ordering + headers>` |
| Atomic Quota Reservation (`rowcount == 1` / Lua) | `<status>` | `<parallel burst test or UNVERIFIED>` |
| Explicit Fail-Open vs. Fail-Closed Store Fallback | `<status>` | `<timeout + emergency cap>` |
```
