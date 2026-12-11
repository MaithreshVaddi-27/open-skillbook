# Cache Coherence, Optimistic Writes & List Identity

## 1. The 5-Beat Optimistic Mutation Contract

Only use optimistic UI when failure probability is low and the action is easily reversible (likes, status toggles, task reorder). For destructive cascades, payments, or server-generated IDs/totals, render an explicit pending state first (`confirm` for destructive writes).

When optimistic updates apply:
1. **Reuse One Key Per Intent:** If the server implements idempotency, mint a key when the user initiates the write and reuse it for all retries of that same intent. A new intent gets a new key; a client key alone does not prevent duplicate writes.
2. **Cancel In-Flight Refetches:** Cancel overlapping list/detail queries for the entity so an old `GET` response cannot land mid-mutation and overwrite the optimistic patch.
3. **Identify Shared Cache Entries:** Include detail and filtered/paginated list entries. Different entities can still share the same list snapshot.
4. **Choose a Rollback Strategy Before Patching:** Serialize overlapping mutation lifecycles, including optimistic cache changes, or keep per-intent patches over confirmed state. On definitive failure, remove only the failed patch and replay remaining patches. Restore a whole snapshot only when no newer mutation or refetch has changed any affected entry. A transport error can leave the server outcome unknown; reconcile before retrying and reuse the same key where supported.
5. **Preserve Pending Edits During Reconciliation:** Rebase pending patches over authoritative data, or defer refetch until overlapping writes settle. Test A failing after B succeeds on the same list: B must remain visible and survive refetch.

---

## 2. Key Stability & URL State Rules

- **Never Use Array Index as React/Vue `key` on Dynamic Lists:** Reordering, prepending, or filtering shifts indices and attaches wrong child component state (checkboxes, input drafts, focus) to different items. Always use stable `item.id`.
- **Keep Shareable State in the URL (`searchParams`):** Pagination, sort order, active search query, and selected tab belong in URL query parameters (`ui-ux-laws`), never buried only in component memory.
