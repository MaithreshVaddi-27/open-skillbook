# Anti-Tautology Patterns & Mutant-Killing Checks

## 1. Classic AI Test Tautologies (Reject Immediately)

| Anti-Pattern | Why It Passes Even When Code Is Broken | Top-1% Fix |
| :--- | :--- | :--- |
| **Mocking the Code Under Test** | `patch("service.validate", return_value=True)` tests Python's mock library, not `validate()` | Run real `validate()`; mock only outbound network/mail/gateway boundaries. |
| **Asserting Mirror Implementation** | `assert total == price * 1.08` repeats buggy float formula from production code | Assert independent expected literal (`1080` minor units for `1000` at `8%`). |
| **Assert-Free "Smoke" Calls** | Calls `process_order(bad)` expecting no error or wraps in `try/except: pass` | Assert exact side effect, return shape, or specific exception (`assertRaises(ValueError)`). |
| **Status-Only API Checks** | `assert res.status_code == 200` ignores wrong fields, missing tenant filter, or DB rollback | Verify response schema, persisted DB state, and cross-tenant `403`/`404` isolation. |

---

## 2. Distinguishing Checks
Choose mutations relevant to the contract. For each, name the distinguishing input and independent assertion. Label the result predicted unless an authorized targeted run starts from a passing baseline. Failure during setup or compilation is not a kill.
1. Flip boundary operator (`<` <-> `<=`, `>=` <-> `>`).
2. Remove an authorization or `tenant_id` check.
3. Change arithmetic/rounding sign or currency decimal exponent.
4. Swallow an exception or return an empty default silently.
5. Reverse or drop sort/tie-breaker order in pagination.

---

## 3. High-Leverage Algebraic Properties (Zero-Guessing Coverage)
- **Roundtrip:** `decode(encode(x)) == x` (serializers, URL/cursor tokens, AST formatters).
- **Idempotence:** `apply(apply(event)) == apply(event)` (webhooks, queues, migrations, normalizers).
- **Conservation:** `sum(split_amounts) == total` and `debits == credits` (billing, quotas, inventory).
- **Monotonicity / Ordering:** Sorted cursor pages produce zero duplicates and zero skipped IDs when ties occur.
