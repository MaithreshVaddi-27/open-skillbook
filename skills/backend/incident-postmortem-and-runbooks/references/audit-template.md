# Incident Postmortem & Runbook Audit Template

```markdown
# Incident Postmortem & Guardrail Report

- **Incident ID & Severity:** `<INC-YYYY-NNN | SEV-1..3>`
- **Impact Window (UTC):** `<YYYY-MM-DD HH:MM UTC -> HH:MM UTC>` (`MTTD: <m> | MTTR: <m>`)
- **Customer Impact:** `<exact scope, error %, affected tenants/workflows>`
- **Audit Tool:** `<scripts/audit_postmortem.py | Tabletop Drill | Static Review>`

---

## Systemic Contributing Factors (Blameless)

1. **Trigger:** `<exact deploy SHA, config diff, or external dependency event>`
2. **Why It Reached Production:** `<missing CI/validation/rollout gate>`
3. **Why Impact Lasted `MTTR`:** `<detection or rollback delay>`

---

## UTC Timeline

| Time (`UTC`) | Event / Observation |
| :--- | :--- |
| `<HH:MM>` | `<deploy / trigger>` |
| `<HH:MM>` | `<customer impact start>` |
| `<HH:MM>` | `<alert / detection (`MTTD`)>` |
| `<HH:MM>` | `<rollback / kill-switch applied>` |
| `<HH:MM>` | `<metrics verified healthy (`MTTR`)>` |

---

## Preventative Action Items

| Category (`Prevent | Detect | Mitigate`) | Concrete Guardrail | Owner | Target Date | Verification Proof |
| :--- | :--- | :--- | :--- | :--- |
| `<Prevent>` | `<CI linter / test / architecture fix>` | `<team/role>` | `<YYYY-MM-DD>` | `<CI check / test>` |
```
