# Behavioral Test & Mutation Audit Template

```markdown
# Test Quality & Anti-Tautology Audit Report

- **Target:** `<test files & paired production modules>`
- **Runner / Command:** `<exact test command or UNVERIFIED>`
- **Static Linter:** `<scripts/audit_tests.py | Static Review>`

---

## High-Risk Test Blind Spots (`P0` / `P1`)

| Severity | Location (`file:line`) | Defect Class | Missing Behavior / Mutant Risk | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Mocked Subject / No Failure Path / Sleep Flake / Skipped Suite / Tautology>` | `<what bug passes silently>` | `<exact test improvement>` |

---

## Distinguishing Checks

| Contract / Test Location | Plausible Mutation | Distinguishing Input | Exact Assertion | Result |
| :--- | :--- | :--- | :--- | :--- |
| `<contract, file:line>` | `<specific change>` | `<case where outcomes differ>` | `<expected observable result>` | `<observed kill/survival, invalid run, or predicted result>` |

A clean static lint result is not a behavioral pass.

## Test Suite Scorecard

| Gate | Status (`PASS | FAIL | UNVERIFIED`) | Notes |
| :--- | :---: | :--- |
| Real Logic Exercised (No Mocked Subject Under Test) | `<status>` | `<boundary-only mocks>` |
| Failure, AuthZ & Boundary Cases Tested | `<status>` | `<401/403, empty, min/max, errors>` |
| Zero `sleep()`, Fixed Ports, or Shared State Flakes | `<status>` | `<clock/port/temp isolation>` |
| Zero Masked Skips (`@skip` / `.skip` / `assert True`) | `<status>` | `<skip count>` |
| Post-Edit Execution Output (Exit `0`, Exact Counts) | `<status>` | `<passed/failed/skipped>` |
```
