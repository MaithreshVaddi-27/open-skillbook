# Protobuf, Async Events & Multi-Deploy Rollouts

## 1. Async Event & Queue Evolution Rules

Unlike synchronous HTTP where deploys finish quickly, async messages sit inside Kafka topics, SQS queues, and Dead-Letter Queues (`DLQs`) for hours or days:
1. **Upcast Old Stored Payloads at Read Time:** Consumers MUST gracefully handle `v(N-1)` queued events for longer than maximum queue retention + retry backoff.
2. **Version Event Envelopes Explicitly Only on Major Breaks:** Keep an additive envelope (`schema_version`, `event_type`) cleanly; avoid inventing `order.created.v2` for every minor optional attribute when additive fields preserve compatibility.
3. **Never Reuse Deleted Protobuf Tags:** Even if zero messages remain in live Kafka, archived replays, backups, or older clients can still hold old wire bytes. Always mark retired tags & names `reserved 3; reserved "old_field";`.

---

## 2. The 3-Deploy Safe Migration Sequence

When a breaking rename or representation change is genuinely needed:
1. **Deploy 1 (Expand Readers + Dual-Write):** Update consumers to read `new_field ?? old_field`. Update producers to write **both** `old_field` and `new_field`.
2. **Deploy 2 (Verify Parity & Backfill):** Backfill persisted records/queues; confirm zero traffic still relies solely on `old_field` via telemetry or deprecation logging.
3. **Deploy 3 (Contract & Cleanup):** Stop writing `old_field` first; after consumer/cache TTL expires, delete legacy reader code cleanly.
