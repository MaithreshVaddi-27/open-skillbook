# Applied Cryptography & Key Hygiene Audit Report

**Target:** `<path or module>`
**Mode:** `Script (`audit_crypto_usage.py`)` | `Manual Inspection`

## Cryptographic Surface Inventory

| Operation | Algorithm / Mode | Nonce / Salt Source | Key ID / Rotation? | Verification Timing Safety |
| :--- | :--- | :--- | :--- | :--- |
| `<Encryption / Password / Webhook>` | `<AES-256-GCM / Argon2id>` | `<CSPRNG 12B>` | `<Yes / No>` | `<hmac.compare_digest / N/A>` |

## Findings

| Severity | Rule / Hazard | Location | Remediation |
| :--- | :--- | :--- | :--- |
| `P0` / `P1` | `<rule-id>` | `<file:line>` | `<AEAD + random nonce / Argon2id / timingSafeEqual / secrets>` |

## Verification

- Tampered tag/AAD & constant-time check tests: `<PASS / FAIL / Not run>`
- Auditor command (`<PY> <skill-dir>/scripts/audit_crypto_usage.py <target> --json`): `<exit code & count | UNVERIFIED>`
