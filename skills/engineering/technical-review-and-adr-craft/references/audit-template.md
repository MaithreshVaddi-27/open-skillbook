# Technical Review & ADR Audit Template

```markdown
# Code Review Response / ADR Brief

- **Target:** `<PR diff / review comments / docs/adr/ directory>`
- **Mode:** `Receiving Review | Reviewing PR | Authoring ADR`

---

## 1. Review Feedback Evaluation (When Triaging Comments)

| Comment / Request | Verified Reality in Code | Verdict (`Accept | Clarify | Push Back`) | Action / Evidence |
| :--- | :--- | :---: | :--- |
| `<comment summary>` | `<checked lines & invariants>` | `<Accept / Push Back>` | `<edit + test OR technical rebuttal>` |

---

## 2. ADR Record Checklist (When Recording Decisions)

| Check | Status (`PASS | FAIL | N/A`) | Notes |
| :--- | :---: | :--- |
| Sequential `NNNN-title.md` Numbering (No Collisions) | `<status>` | `<scripts/audit_adrs.py output>` |
| Explicit `Status` + Valid `Superseded by` Link | `<status>` | `<lifecycle state>` |
| Concrete `Alternatives` + Positive/Negative `Consequences` | `<status>` | `<revisit trigger specified>` |
```
