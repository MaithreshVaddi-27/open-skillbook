# Outbox, Idempotency, Retries & Dead-Letter Queues

## 1. Transactional Outbox Pattern
1. Inside the business DB transaction: insert/update domain row **and** insert an `outbox_events` row (`id`, `aggregate_id`, `event_type`, `payload`, `created_at`, `published_at`).
2. A relay worker (or CDC connector like Debezium) publishes unpublished rows in order (`ORDER BY id` / `FOR UPDATE SKIP LOCKED`) and marks `published_at = now()`.
3. Consumers **still** enforce idempotency because relay crashes right after publish can emit an event twice (*at-least-once delivery*).

---

## 2. Idempotent Consumer State Machine
- Deduplicate on deterministic key (`event_id` or `Idempotency-Key + actor + request_hash`) backed by a DB `UNIQUE` constraint:
  - `processing` -> reject concurrent duplicate or return `409 Conflict` / retry later.
  - `succeeded` -> return cached response (`POST` API) or ACK/skip (`queue` worker).
  - `failed_retryable` -> eligible for bounded retry.
  - `failed_terminal` -> route to DLQ without retrying forever.

---

## 3. Bounded Retries, Full Jitter & Poison Pills
- **Formula (Full Jitter):** `delay = random(0, min(max_delay, base_delay * (2 ** attempt)))` — prevents synchronized retry spikes across thousands of workers.
- **Classify Errors Strictly:**
  - *Retryable:* Network timeout, `408`, `429` (honor `Retry-After`), `502`/`503`/`504`.
  - *Non-Retryable (Poison Pill -> DLQ immediately):* Malformed JSON schema, `400`/`422`, missing required entity after grace window.
- **DLQ Redrive Contract:** Always log `dlq_reason`, `attempt_count`, and redacted correlation IDs; provide a safe replay tool that honors idempotency keys.
