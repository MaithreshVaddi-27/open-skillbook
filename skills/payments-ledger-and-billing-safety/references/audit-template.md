# Payments, Ledger & Billing Audit Template

```markdown
# Payments, Ledger & Billing Safety Audit

- **Target:** `<checkout handlers, pricing math, ledger models, webhook consumers>`
- **Mode:** `Audit (Read-Only) | Harden`
- **Verification Tool:** `<scripts/check_money_safety.py | Unit/Sandbox Tests | Static Review>`

---

## Critical Financial Integrity & Tampering Risks (`P0` / `P1`)

| Severity | Location (`file:line`) | Risk Class | Observed Evidence | Safe Remediation |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Client Price Trust / Float Math / Missing Webhook Auth / Out-of-Order State / Zero-Decimal Bug>` | `<snippet>` | `<server lookup / minor-unit / ledger fix>` |

---

## Billing & Ledger Scorecard

| Control | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Notes |
| :--- | :---: | :--- |
| Integer Minor Units / `Decimal` + Currency Exponent (`JPY=0`) | `<status>` | `<rounding & split conservation>` |
| Server-Side Price, Tax & Quantity Validation | `<status>` | `<no client amount/discount trust>` |
| `Idempotency-Key` Bound to `(order_id, amount, currency)` | `<status>` | `<retry behavior>` |
| Raw-Body Webhook HMAC Verification + `(provider, event_id)` Dedup | `<status>` | `<out-of-order timestamp guard>` |
| Immutable Append-Only Ledger & Bounded Atomic Refunds | `<status>` | `<balance >= 0 guard>` |
```
