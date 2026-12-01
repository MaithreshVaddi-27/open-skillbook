# SLIs, SLOs & Actionable Burn-Rate Alerting

## 1. Exact SLI Definitions (Match Numerator & Denominator)
- **Availability SLI:** `good_requests / valid_requests`
  - Define **valid** explicitly (typically exclude synthetic `/healthz`, `4xx` client-bad-syntax if appropriate—document clearly so bot traffic or invalid client auth doesn't silently distort SLOs).
- **Latency SLI:** `requests_faster_than_T / valid_requests`
  - Align histogram buckets directly with `T` (e.g., if SLO is `p95 <= 300ms`, ensure `0.3` / `300ms` is an exact histogram `le` bucket boundary—interpolation across wide `[0.1, 1.0]` buckets yields wrong SLO math!).

---

## 2. Multi-Window Error-Budget Burn Alerts (Stop Alert Fatigue)

| Alert Tier | Burn Rate & Windows | Action |
| :--- | :--- | :--- |
| **Page (Critical)** | e.g., `14.4x` budget burn over **1h AND 5m** (exhausts 30d budget in ~2 days if sustained) | Immediate human page (`PagerDuty`/`Opsgenie`) + required `runbook_url`. |
| **Ticket / Warning** | e.g., `3x–6x` burn over **6h AND 30m** (or `1x` over 3d) | Async engineering ticket/Slack warning; investigate next business day. |
| **Resource / Predictive** | Queue lag / connection pool `> 85%` sustained | Capacity check only; do not page unless user SLI/burn is impacted. |

- **Require Both Long & Short Windows:** Pairing `1h` + `5m` avoids paging on a 30-second transient blip *and* stops an alert 55 minutes after recovery.
- **Explicit No-Data / Scrape-Loss Rule:** Specify alert behavior when metrics stop arriving (`NoData -> Alerting` for critical scrape/collector failure, or dedicated dead-man's heartbeat).

---

## 3. Mandatory Alert & Runbook Metadata Contract
Every alert definition should include:
- `summary` + exact user impact (`"Checkout 5xx error budget burning 14x"`),
- `owner` (team/service slug),
- `runbook_url` (first 3 verification queries + rollback/mitigation steps),
- tested threshold in staging/dry-run before broad rollout.
