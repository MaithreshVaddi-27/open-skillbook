# Browser Storage & Offline Sync Audit Report

**Target:** `<path or frontend module>`
**Mode:** `Script (`audit_browser_storage.py`)` | `Manual Static Inspection`

## Persistence & Sync Inventory

| Store / Mechanism | Purpose & Keys | Tenant/Logout Cleared? | Quota & Parse Guards | Schema / Sync Strategy |
| :--- | :--- | :--- | :--- | :--- |
| `<localStorage / IDB / Outbox>` | `<keys / tables>` | `Yes / No` | `<try-catch / fallback>` | `<version / CAS / idempotency>` |

## Findings

| Severity | Rule / Hazard | Location | Remediation |
| :--- | :--- | :--- | :--- |
| `P0` / `P1` | `<rule-id>` | `<file:line>` | `<remove token from storage / wrap quota & JSON.parse / add IDB onversionchange>` |

## Verification

- Restricted/corrupt storage check (malformed JSON + mocked `QuotaExceededError`): `<PASS / FAIL / Not run>`
- Multi-tab IDB upgrade & offline duplicate-replay test: `<PASS / FAIL / N/A>`
- Auditor command (`<PY> <skill-dir>/scripts/audit_browser_storage.py <target> --json`): `<exit code & count | UNVERIFIED>`
