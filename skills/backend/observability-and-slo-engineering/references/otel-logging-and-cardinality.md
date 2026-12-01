# OpenTelemetry, Structured Logging & Cardinality Budgets

## 1. Metric Cardinality Budget Rules
A metric series exists for every unique `(metric_name, label_1, label_2, ...)` combination (`cardinality = product of distinct label values`):
- **Forbidden Metric Labels (`P1`):** `user_id`, `account_id`, `request_id`, `trace_id`, `session_id`, `email`, `ip`, `timestamp`, `uuid`, or raw request URLs containing IDs (`/orders/98412`).
- **Required Normalization:** Map dynamic paths to route patterns (`/orders/{id}`), collapse error messages to bounded `error_code` enums (`DB_TIMEOUT`, `UPSTREAM_429`), and group status codes cleanly (`2xx`/`4xx`/`5xx` when detailed codes aren't needed).
- **Core Signal Sets:**
  - **RED (Services):** Request **R**ate, **E**rror rate, **D**uration histogram.
  - **USE (Resources):** Pool/CPU/Memory **U**tilization, **S**aturation (queue depth/waiters), **E**rrors.

---

## 2. Privacy-Safe Structured JSON Logging
- Emit single-line JSON in non-local environments with consistent keys:
  `timestamp` (ISO-8601 UTC), `level`, `service`, `env`, `version`, `trace_id`, `span_id`, `event`, `duration_ms`, and optional safe metadata.
- **Strict Redaction / Allowlist Rule:** Explicitly allowlist logged properties rather than serializing `req`, `headers`, `cookies`, `env`, or raw user payloads. Even debug logs must redact `Authorization`, `Cookie`, `Set-Cookie`, `password`, `api_key`, `refresh_token`, and PII (`ssn`, full card numbers).

---

## 3. OpenTelemetry Trace Propagation & Sampling
- Propagate W3C `traceparent` / `tracestate` headers across HTTP servers, async queues (inject into message headers/outbox payload), and downstream HTTP clients.
- Use **tail-based sampling** (or rate-limited head sampling + **100% capture for errors and slow tail traces**) so rare latency spikes aren't discarded before inspection.
