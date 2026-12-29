# Isolation & Interleaving Audit Report

## Scope & Engine Assumptions
- Target workflow / SQL handlers: `<files:lines>`
- Engine & isolation level: `<postgres|mysql-innodb|sqlite-wal> / <isolation | UNVERIFIED>`
- Safety invariant(s): `<predicate that must always hold>`
- Model-checker command: `<PY> <skill-dir>/scripts/model_check_interleavings.py ... --json`
- Exploration bound: `<states_explored>/<max_states>, bounded_complete=<true|false>`

## Confirmed Anomalies / Counterexamples
| Severity | Rule | Location / Invariant | Minimal Interleaving Trace |
| :--- | :--- | :--- | :--- |
| `P0` | `<G2-item \| invariant-violated>` | `<id>` | `<step 1 -> step 2 -> ...>` |

## Recommended Fix & Re-Verification
- Exact concurrency control: `<SERIALIZABLE + 40001 retry | parent row FOR UPDATE | CAS | BEGIN IMMEDIATE | fencing token>`
- Side-effect safety on retry: `<outbox / idempotency key / no external I/O inside tx>`
- Post-fix model result: `<PASS within N states | UNVERIFIED>`

## Limitations / Unverified Scope
- `<live DB concurrency test run | unmodeled triggers/replicas/poolers>`
