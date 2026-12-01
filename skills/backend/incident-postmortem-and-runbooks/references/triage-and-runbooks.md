# Live Outage Triage & Executable Runbooks

## 1. The Outage Priority Sequence

1. **Assess Blast Radius & Severity:** Quantify affected users/endpoints/tenants cleanly (`100% EU checkout errors` vs `1% background report delay`).
2. **Preserve Brief Volatile Evidence (60s):** Grab current failing SHA, pod/worker status, recent logs, and heap/goroutine/connection pool counts before restarting containers wipes state.
3. **Mitigate First (Fastest Reversible Move):** Roll back recent deploy (`git`/`container` image), disable recent feature flag (`feature-flags-and-experimentation`), or shed non-critical traffic. Never push an unreviewed live hotfix while users are actively failing if a proven rollback exists!
4. **Verify Recovery Beyond 1 Metric:** Confirm error rate, p95 latency, queue lag, and downstream payment/DB locks stay green for >= 15 minutes before declaring resolved.

---

## 2. Executable Runbook Checklist

Every production runbook section MUST include:
- **Trigger / Alert Condition:** Exact metric threshold + dashboard/log link.
- **Pre-Flight Check:** Read-only command proving the runbook matches the live symptom (never skip verification before running destructive actions!).
- **Mitigation Steps:** Copy-pasteable commands with explicit placeholders (`<ENV>`, `<TENANT>`), expected output, and safety limits.
- **Rollback / Abort Trigger:** Exact command to undo the mitigation step if metrics worsen.
