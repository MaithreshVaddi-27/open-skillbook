# Synthetic Fixtures & PII Scrubbing Audit Report

**Target:** `<path, fixture set, or anonymizer script>`
**Mode:** `Script (`audit_fixtures_and_pii.py`)` | `Manual Inspection`

## Data Surfaces & Controls

| Surface / Table | Sensitive Fields | Transform / Generation Strategy | Allowlist Enforced? | Safe Format Verified? |
| :--- | :--- | :--- | :--- | :--- |
| `<users / logs / evals>` | `<email, phone, token>` | `<HMAC + pepper / RFC2606 synthetic>` | `Yes / No` | `Yes / No` |

## Findings

| Severity | Rule / Hazard | Location | Remediation |
| :--- | :--- | :--- | :--- |
| `P0` / `P1` | `<rule-id>` | `<file:line>` | `<replace with HMAC+pepper / RFC 2606 domain / strip live secret>` |

## Verification

- Determinism & schema validity check (2 identical factory runs + constraint check): `<PASS / FAIL / N/A>`
- Residual PII / reserved-domain scan (`<PY> <skill-dir>/scripts/audit_fixtures_and_pii.py <target> --json`): `<exit code & count | UNVERIFIED>`
