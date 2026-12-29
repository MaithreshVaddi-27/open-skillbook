# Differential Security & Supply-Chain Audit Report

## Snapshot Scope
- Base / Before: `<SHA or directory>`
- Tip / After: `<SHA or directory>`
- Auditor command: `<PY> <skill-dir>/scripts/audit_diff_and_supply_chain.py ... --json`

## Findings
| Severity | Rule | Location | Evidence / Taint Chain | Remediation |
| :--- | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `<rule>` | `<file:line or pkg>` | `<detail, secrets [REDACTED]>` | `<fix>` |

## Unverified Scope
- `<dynamic reflection, non-Python cross-file flows, live registry maintainer checks>`
