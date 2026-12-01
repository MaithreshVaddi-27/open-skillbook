# Browser E2E & UI Automation Audit Template

```markdown
# Browser E2E Suite Audit Report

- **Target:** `<test directory, Playwright/Cypress config, fixtures>`
- **Runner:** `<Playwright | Cypress | Selenium>`
- **Verification Tool:** `<scripts/audit_e2e.py | Parallel Repeat Run | Static Review>`

---

## Flake & Integrity Findings (`P0` / `P1`)

| Severity | Location (`file:line`) | Anti-Pattern | Observed Defect | Concrete Remediation |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Sleep / networkidle / Brittle Selector / Shared State / Mocked API / .only>` | `<exact evidence>` | `<deterministic fix>` |

---

## Suite Reliability Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Semantic Locators (`getByRole`/`Label`/`testid`) | `<status>` | `<ratio / brittle selectors removed>` |
| Zero Arbitrary Sleeps & `networkidle` Calls | `<status>` | `<web-first assertions used>` |
| Per-Worker Data & Auth Isolation | `<status>` | `<parallel worker safety>` |
| Real Stack Coverage (No Internal `/api/*` Stubs) | `<status>` | `<reload persistence verified>` |
| CI Artifacts & Console/`5xx` Error Listeners | `<status>` | `<trace + pageerror traps>` |
| Parallel Repeat Run (`--repeat-each` / `--workers`) | `<status>` | `<exact command + pass rate or UNVERIFIED>` |
```
