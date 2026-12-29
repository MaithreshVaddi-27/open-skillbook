# Stateful Testing, `ddmin` Shrinking & Harness Audits

## 1. Delta Debugging (`ddmin`)

Given a failing sequence `S` of length `L` and oracle predicate `fails(cand)`:
1. Verify `fails(S)` reproduces **3/3 times** first; if not, classify as `FLAKY` and stop shrinking (shrinking flaky failures chases noise).
2. Partition `S` into `n` chunks (start `n = 2`).
3. If removing any chunk preserves `fails(...)`, replace `S` with the complement and keep `n = max(n - 1, 2)`.
4. Otherwise double granularity `n = min(n * 2, len(S))` until `n == len(S)` (1-minimal).
5. For integers, binary-search magnitude toward `0` while `fails(cand)` stays true.
6. Persist the shrunk input as a permanent deterministic regression unit test.

## 2. Stateful Model-Based Testing

Single-call fuzzing misses bugs caused by history (`insert(k) -> delete(k) -> snapshot() -> insert(k) -> rollback()`):
- Model operations as small tagged commands: `("put", k, v)`, `("del", k)`, `("get", k)`, `("compact",)`.
- Maintain a trivially simple reference model (usually a Python `dict` or `list`).
- After each command, assert both return-value parity **and** full-state invariants (no phantom keys, monotonic IDs, bounded size).
- Shrink the **command sequence** with `ddmin` when a sequence diverges — the shrunk reproducer is usually 3–5 calls.

## 3. Common Fuzz / Property-Test Harness Anti-Patterns

- **Swallowed exceptions (`except Exception: return`):** Turns real crashes into silent passes. Always re-raise unexpected exceptions and only catch the domain's documented validation error class.
- **Vacuous `assume()` / `fc.pre()` filtering:** Filtering out >50% of generated examples wastes budget and hides edge cases; construct valid-by-construction generators instead.
- **Unseeded randomness inside properties:** Breaks replay of CI failures; inject seeded generators (`random.Random(seed)`, Hypothesis `@seed`, `fast-check` `seed`).
- **Missing assertions:** `@given(...)` functions that only exercise code paths without asserting an oracle/invariant prove at most "didn't raise".
- **Unbucketed duplicate crashes:** Deduplicate findings by `(kind, error_type, top_frame)` so one hot defect doesn't mask a second distinct failure mode.
