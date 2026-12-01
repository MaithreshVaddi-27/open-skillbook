# Checkout Integrity, Idempotency & Webhook State Machines

## 1. Checkout & Idempotency Rules
- **Server-Owned Cart Pricing:** Accept `[{ price_id, quantity }]` from client (`quantity` integer `>= 1` and bounded); look up active pricing, currency, and trial eligibility exclusively on the server.
- **Idempotency Keys:** Generate or accept an `Idempotency-Key` bound to `(actor_id, order_id, amount_minor, currency)`. If cart items/amount change, generate a **new** key—reusing an old key with a changed amount fails or serves stale totals.
- **Test vs. Live Mode Isolation:** Refuse live-key secrets in dev/staging, reject mock webhooks in production, and check `livemode` on webhook payloads matches app environment.

---

## 2. Raw-Body Webhook Verification & Out-of-Order Resilience
1. **Verify Over Unparsed Raw Request Bytes:** JSON body parsers re-serialize whitespace/keys and break HMAC signatures. Capture raw bytes *before* JSON parsing and verify with constant-time compare / provider SDK `constructEvent`.
2. **Enforce Unique Event Deduplication (`At-Least-Once` Webhooks):** Insert `(provider, event_id)` inside the same DB transaction as the state transition (`ON CONFLICT DO NOTHING` -> return `200 OK` immediately on conflict).
3. **Out-of-Order & Retry Ordering:**
   - Webhooks arrive out of order (`subscription.deleted` followed by delayed `invoice.paid`).
   - Store `last_provider_event_at` (or fetch the latest canonical subscription/payment object from the provider API) and reject stale transitions that would resurrect a canceled subscription.
4. **Keep Webhook Handlers Fast:** Persist verified event & enqueue heavy fulfillment (`PDF invoice`, `welcome email`, `seat provisioning`) via transactional outbox/worker, returning `2xx` within provider timeouts (`<= 5s`).
