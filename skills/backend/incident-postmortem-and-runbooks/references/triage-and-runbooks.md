# Live Outage Triage & Executable Runbooks

## 1. The Outage Priority Sequence

1. **Assess Blast Radius & Severity:** Quantify affected users/endpoints/tenants cleanly (`100% EU checkout errors` vs `1% background report delay`).
2. **Preserve Relevant Evidence:** Ask the operator for the deployed revision, UTC timeline, impact metrics, and redacted diagnostic excerpts. Collect directly only when authorized for that source and target; sensitive dumps require explicit scope and protected handling.
3. **Recommend Reversible Containment:** Check schema/config compatibility, accepted writes, and blast radius before recommending rollback. If any of those are unknown, state the gap and prefer a compatible containment option. Carry out changes or post updates only with authorization for the action and target.
4. **Verify Recovery:** Agree on indicators and an observation window suited to traffic and background work. Confirm customer impact and relevant downstream effects recover; if only part of the system was checked, record that scope instead of declaring full resolution.

---

## 2. Executable Runbook Checklist

Every production runbook section MUST include:
- **Trigger / Alert Condition:** Exact metric threshold + dashboard/log link.
- **Pre-Flight Check:** Read-only command proving the runbook matches the live symptom (never skip verification before running destructive actions!).
- **Mitigation Steps:** Copy-pasteable commands with explicit placeholders (`<ENV>`, `<TENANT>`), expected output, and safety limits.
- **Rollback / Abort Trigger:** Exact command to undo the mitigation step if metrics worsen.
