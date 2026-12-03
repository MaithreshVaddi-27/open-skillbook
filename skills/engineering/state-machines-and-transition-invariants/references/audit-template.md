# State Machines & Transition Invariants Audit Template

```markdown
# State Machine & Transition Audit Report

- **Target:** `<entity models, transition table JSON/dict, DB update handlers, workers>`
- **Mode:** `Design | Concurrency & Graph Audit`
- **Verification Tool:** `<scripts/audit_state_machines.py | Concurrent CAS Tests | Static Review>`

---

## Graph & Concurrency Defects (`P0` / `P1`)

| Severity | Location / State | Defect Class | Observed Behavior | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line or state>` | `<Boolean Soup / Missing CAS / Unreachable / Dead End / Lock Held Across I/O>` | `<exact evidence>` | `<deterministic remediation>` |

---

## Transition Integrity Scorecard

| Invariant | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Single Canonical `status` Enum + Explicit Table | `<status>` | `<no coupled status booleans>` |
| Atomic DB CAS (`WHERE status = :from`) + `rowcount == 1` | `<status>` | `<concurrent double-transition proof>` |
| Reachability & Non-Terminal Exit Coverage | `<status>` | `<scripts/audit_state_machines.py --table>` |
| Terminal State Immutability & Out-of-Order Safety | `<status>` | `<invalid jumps rejected cleanly>` |
| External I/O Outside DB Locks + Lease Recovery | `<status>` | `<2-phase intermediate + sweeper>` |
```
