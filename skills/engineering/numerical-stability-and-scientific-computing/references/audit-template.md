# Numerical Stability & Scientific Computing Audit Report

**Target:** `<path or module>`
**Mode:** `Script (`audit_numerical_hazards.py`)` | `Manual Inspection`

## Numerical Integrity Inventory

| Component / Kernel | Precision (`f32/f64`) | Conditioning / Formula Risks | NaN / Bounds Check? | RNG & Unit Isolation |
| :--- | :--- | :--- | :--- | :--- |
| `<function / solver>` | `<float64>` | `<logsumexp / Welford / direct solve>` | `Yes / No` | `<default_rng / meters>` |

## Findings

| Severity | Rule / Hazard | Location | Remediation |
| :--- | :--- | :--- | :--- |
| `P0` / `P1` | `<rule-id>` | `<file:line>` | `<max-shift logsumexp / isclose / default_rng / float64 sum>` |

## Verification

- Scale-stress & edge test (`1e-12`, `1e9`, NaN guard, shape check): `<PASS / FAIL / Not run>`
- Auditor command (`<PY> <skill-dir>/scripts/audit_numerical_hazards.py <target> --json`): `<exit code & count | UNVERIFIED>`
