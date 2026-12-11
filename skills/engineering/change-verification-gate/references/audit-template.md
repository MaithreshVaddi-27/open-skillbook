# Change Verification Gate Report Template

```markdown
# Change Verification Gate

- **Review scope and snapshot:** `<index, working tree, base/tip commits, or supplied files>`
- **Verdict:** `PASS | FAIL | BLOCKED | CONDITIONAL` — `<deciding evidence or gap>`

---

## Diff & Risk Findings

| Severity | Location (`file:line`) | Category | Finding | Required Action |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `<path:line>` | `<Scope Creep | Silent Failure | Trust Boundary | Weak Test>` | `<evidence>` | `<fix>` |

---

## Verification Evidence Ledger

| Check (required or optional) | Command or CI Source | Tested Snapshot and Coverage | Observed Result or Gap |
| :--- | :--- | :--- | :--- |
| `<tests>` | `<exact command or job link>` | `<revision, paths/suites, filters, mocks, skips>` | `<exit and counts, or why unverified>` |

---

## Unverified / Blocked Surfaces
- `<Explicitly list any skipped suites, missing integration environments, or manual checks not executed.>`
```
