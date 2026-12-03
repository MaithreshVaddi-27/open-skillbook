# Transition Tables, Boolean Decomposition & Atomic CAS

## 1. Decomposing Boolean Flag Soup

If an entity has `k` booleans (`is_verified`, `is_active`, `is_suspended`, `is_deleted`), there are `2^k` combinations—most of which are nonsense (`is_deleted=True, is_active=True`). Replace coupled booleans with **one** explicit state enum:

```python
ALLOWED_TRANSITIONS: dict[tuple[str, str], str] = {
    ("draft", "submit"): "pending_review",
    ("pending_review", "approve"): "active",
    ("pending_review", "reject"): "rejected",
    ("active", "suspend"): "suspended",
    ("suspended", "reinstate"): "active",
    ("active", "archive"): "archived",
}
```

Any `(current_state, event)` missing from `ALLOWED_TRANSITIONS` MUST fail explicitly (or return an explicit idempotent no-op ONLY when `current_state == target_state` for a documented idempotent retry).

---

## 2. Atomic Compare-And-Swap (`CAS`) Rules

1. **Always Include `AND status = :expected_from` in SQL Updates:**
   ```sql
   UPDATE orders
      SET status = :to_state,
          version = version + 1,
          updated_at = NOW()
    WHERE id = :order_id
      AND status = :expected_from;
   ```
   Check affected `rowcount == 1`. If `rowcount == 0`, reload or fail cleanly with `409 Conflict` (`ConcurrentStateTransitionError`)—never proceed to trigger downstream emails or refunds!
2. **Add an Append-Only `state_transitions` Audit Log:** Record `(entity_id, from_state, to_state, event, actor_id, created_at)` in the same DB transaction as the `UPDATE` so you can reconstruct every transition cleanly.
