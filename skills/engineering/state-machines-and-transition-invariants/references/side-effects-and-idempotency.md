# External Side Effects, Lease Recovery & Idempotency

## 1. Two-Phase Transition Around External I/O

Calling payment gateways, webhooks, or LLM APIs *inside* a database transaction holds row/pool locks for seconds; updating state *after* the HTTP call creates race windows where two threads charge twice.

**Safe Two-Phase Pattern:**
1. **Claim:** Execute atomic CAS `paid -> refund_pending` (`lease_expires_at = now + 5m`) + commit transaction cleanly. Only the winner (`rowcount == 1`) calls Stripe with `Idempotency-Key: refund:{order_id}`.
2. **Finalize:** On gateway success, commit `refund_pending -> refunded`. On permanent failure, transition `refund_pending -> refund_failed`.
3. **Sweep Zombies:** A background sweeper periodically scans `status = 'refund_pending' AND lease_expires_at < NOW()` to re-query Stripe using the exact idempotency key and resolve stuck rows—zero permanent zombie records!

---

## 2. Out-of-Order & Duplicate Delivery Rules

- **Never Let Stale Events Regress State:** If `invoice.payment_succeeded` already moved `status` to `paid`, a delayed `invoice.created` webhook MUST NOT reset `status` to `open`.
- **Keep Terminal States Immutable:** `refunded`, `cancelled`, `archived`, and `completed` must never silently transition back to `pending`/`active`. Require creating a fresh child entity (`reopened` job ID) if re-work is requested.
