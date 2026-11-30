# Change Verification Gate Report Template

```markdown
# Change Verification Gate

- **Scope:** `<git range, PR, or changed files>`
- **Verdict:** **`PASS` | `FAIL` | `BLOCKED`**

---

## Diff & Risk Findings

| Severity | Location (`file:line`) | Category | Finding | Required Action |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `<path:line>` | `<Scope Creep | Silent Failure | Trust Boundary | Weak Test>` | `<evidence>` | `<fix>` |

---

## Verification Evidence Ledger

| Check | Exact Command | Scope (`Full / Filtered / Mocked`) | Exit Code & Observed Result |
| :--- | :--- | :--- | :--- |
| `<Tests>` | `<cmd>` | `<Full / Filtered>` | `<exit 0: N passed, 0 failed, 0 skipped>` |
| `<Lint / Types / Build>` | `<cmd>` | `<Full>` | `<PASS / FAIL / BLOCKED>` |

---

## Unverified / Blocked Surfaces
- `<Explicitly list any skipped suites, missing integration environments, or manual checks not executed.>`
```
