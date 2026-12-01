# Minor-Unit Money Math, Rounding & Double-Entry Ledgers

## 1. Currency Exponents & Arithmetic Rules
- **Never Assume Exponent = 2:** Store `(amount_minor: int64, currency: char(3))` alongside the ISO-4217 minor-unit exponent (`USD/EUR/INR: 2`, `JPY/KRW/VND: 0`, `KWD/BHD/OMR: 3`). Multiplying `1000 JPY` by `100` charges **100x too much**.
- **Use `Decimal` for Percentages (Tax / Fees / Proration):** Convert `amount_minor` to exact `Decimal`, apply rate, quantize cleanly, and cast back to integer minor units—never binary `float`.
- **Largest-Remainder Split Allocation:** When splitting `$10.00` across 3 seats (`333 + 333 + 334`), allocate base `floor(total / n)` and distribute the `remainder = total % n` pennies deterministically so `sum(parts) == total` holds identically.

---

## 2. Double-Entry & Append-Only Ledger Rules
- **Immutable Ledger Rows:** Never overwrite an existing transaction's amount when a partial refund or chargeback occurs—insert a new typed row (`refund`, `chargeback`, `fee_adjustment`) referencing `parent_tx_id`.
- **Per-Account Conservation Check:** Validate `(debits_sum - credits_sum)` invariant in tests and disallow negative balances unless explicitly permitted (`WHERE balance_minor >= amount_minor` in one atomic SQL statement).
- **Refund Bounds:** Verify `new_refund_minor <= (captured_minor - already_refunded_minor)` atomically before triggering provider refund API.
