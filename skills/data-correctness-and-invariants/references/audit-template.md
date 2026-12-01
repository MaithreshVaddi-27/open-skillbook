# Data Correctness & Invariants Audit Template

```markdown
# Data Correctness & Edge-Case Audit Report

- **Target:** `<datetime modules, parsers, CSV exporters, state machines, file I/O>`
- **Mode:** `Audit (Read-Only) | Fix`
- **Verification Tool:** `<scripts/check_data_hazards.py | Unit Edge Tests | Static Review>`

---

## Data-Corruption & Edge-Case Defects (`P0` / `P1`)

| Severity | Location (`file:line`) | Hazard Class | Observed Evidence | Safe Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Naive UTC / cp1252 Encoding / Falsy Zero / CSV Injection / Lexical Sort / Invalid State Transition>` | `<snippet>` | `<exact invariant fix>` |

---

## Correctness Invariants Scorecard

| Invariant | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Notes |
| :--- | :---: | :--- |
| Aware UTC Past Instants & `(wall_time, IANA)` Future Schedules | `<status>` | `<DST & JS date-string checks>` |
| Zero / Empty / `False` Preserved (`is None` / `??`) | `<status>` | `<no falsy \|\| / or bugs>` |
| Explicit UTF-8 File I/O & Unicode Grapheme/Byte Bounds | `<status>` | `<Windows cp1252 safe>` |
| Safe CSV Export, Strict Parsing & Numeric `.sort()` Comparators | `<status>` | `<formula escape, NaN/Inf>` |
| Atomic Allowed-Transition State Machine | `<status>` | `<CAS / WHERE status IN ...>` |
```
