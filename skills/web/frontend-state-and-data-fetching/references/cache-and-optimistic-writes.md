# Cache Coherence, Optimistic Writes & List Identity

## 1. The 5-Beat Optimistic Mutation Contract

Only use optimistic UI when failure probability is low and the action is easily reversible (likes, status toggles, task reorder). For destructive cascades, payments, or server-generated IDs/totals, render an explicit pending state first (`confirm` for destructive writes).

When optimistic updates apply:
1. **Generate Idempotency Key Per Intent:** Mint `idempotencyKey = crypto.randomUUID()` when the mutation starts so automatic/manual retries cannot duplicate writes.
2. **Cancel In-Flight Refetches:** Cancel overlapping list/detail queries for the entity so an old `GET` response cannot land mid-mutation and overwrite the optimistic patch.
3. **Snapshot Every Affected Cache Key:** Save the exact previous values for **both** the detail cache and every active filtered/paginated list cache touching that entity.
4. **Patch Lock-Step & Rollback Verbatim:** On network/server error, restore the saved snapshots verbatim—never compute an approximate inverse (`count - 1`).
5. **Invalidate on Settle:** Reconcile authoritative server timestamps, derived counts, and permissions once the request settles.

---

## 2. Key Stability & URL State Rules

- **Never Use Array Index as React/Vue `key` on Dynamic Lists:** Reordering, prepending, or filtering shifts indices and attaches wrong child component state (checkboxes, input drafts, focus) to different items. Always use stable `item.id`.
- **Keep Shareable State in the URL (`searchParams`):** Pagination, sort order, active search query, and selected tab belong in URL query parameters (`ui-ux-laws`), never buried only in component memory.
