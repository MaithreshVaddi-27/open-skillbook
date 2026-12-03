# Atomic Quota Metering, Reservations & Store Failures

## 1. Credit & Token Budget Reservation (`Reserve -> Run -> Settle`)

Checking `if account.credits > 0:` before an AI/email call and updating `account.credits -= used` afterward fails under **two simultaneous requests** (both read `1`, both pass!).

**Mandatory Atomic Reserve Pattern:**
1. **Reserve Worst-Case Cost Upfront Atomically:**
   ```sql
   UPDATE wallets
      SET credits_remaining = credits_remaining - :max_cost
    WHERE tenant_id = :tenant_id
      AND credits_remaining >= :max_cost;
   ```
   Abort with `402` / `429` immediately if `rowcount == 0`.
2. **Execute Expensive Work (LLM / SMS / Export):** Never hold the DB transaction open during external I/O.
3. **Settle Unused Delta:** Refund `(max_cost - actual_cost)` cleanly via an idempotent ledger entry keyed by `request_id` (or full refund on clean pre-execution failure).

---

## 2. Failure Mode Matrix (`Fail-Open` vs `Fail-Closed`)

- **Fail-Open (With Strict In-Memory Per-Pod Emergency Cap):** Standard SaaS reads, `/auth/login` (avoid locking out legitimate customers during brief Redis blips).
- **Fail-Closed:** Expensive uncached LLM completions, outbound SMS/OTP triggers, metered credit consumption (never leak uncapped financial spend when Redis times out!).
