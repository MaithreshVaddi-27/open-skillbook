# Realtime Streaming & WebSocket Audit Template

```markdown
# Realtime Streaming & WebSocket Audit Report

- **Target:** `<WS endpoints, SSE streams, pub-sub fan-out, client reconnect wrapper>`
- **Transport Fit:** `<SSE | WebSocket | Webhooks | Polling>` (`JUSTIFIED | OVERENGINEERED`)
- **Verification Tool:** `<scripts/audit_realtime.py | Live Reconnect/Disconnect Test | Static Review>`

---

## Critical Realtime & Security Findings (`P0` / `P1`)

| Severity | Location (`file:line`) | Defect Class | Observed Behavior | Concrete Remediation |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<CSWSH / Stale Auth / Slow Consumer OOM / No Jitter / Missing Abort>` | `<exact evidence>` | `<deterministic fix>` |

---

## Transport & Resilience Scorecard

| Control | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Simplest Fit (SSE Before WS When 1-Way) | `<status>` | `<directionality justification>` |
| Strict `Origin` Allowlist + Auth Before `accept()` | `<status>` | `<handshake & CSWSH checks>` |
| Session Revocation & Per-Message Room AuthZ | `<status>` | `<revocation / room membership>` |
| Bounded Frame Size & Slow-Consumer Queue Policy | `<status>` | `<maxsize + write timeout>` |
| Heartbeat Timeout & Graceful Drain (`1001`) | `<status>` | `<ping/pong + SIGTERM drain>` |
| Backoff + Jitter & `Last-Event-ID` / Cursor Resume | `<status>` | `<reconnect + upstream abort>` |
```
