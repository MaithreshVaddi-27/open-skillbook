# Differential Fuzzing & Metamorphic Testing Report

- **Mode:** `<audit-harness | diff | metamorphic>` | **Seed:** `<seed>` | **Iterations:** `<N>`
- **Execution Authorization:** `<READ_ONLY | EXPLICIT_ALLOW_EXEC>` | **Timeout / Cap:** `<ms / bytes>`

## Oracle & Canonicalization Contract

- **Relation / Reference:** `<e.g. fast.py vs ref.py | permutation>`
- **Equality Rules:** `<exact | abs_tol/rel_tol | NaN policy | -0.0 policy>`

## Findings (`P0`–`P2`)

| Severity | Rule / Bucket | Location / Size | Repro | Summary |
| :--- | :--- | :--- | :--- | :--- |

## Shrunk Counterexamples (`ddmin`)

- **Bucket:** `<kind:tag>` | **Determinism:** `<3/3 | FLAKY>`
- **Original size -> Shrunk size:** `<orig -> shrunk>` (`<steps>` shrink steps)
- **Minimal Input:** `<compact JSON / hex>`
- **Target Output vs Reference/Transformed Output:** `<comparison>`
- **Recommended Permanent Regression Test:** `<assertion snippet>`

## Unverified Scope

- Generator coverage gaps (e.g., deep grammar stages, coverage feedback, concurrent threads): `<list>`
