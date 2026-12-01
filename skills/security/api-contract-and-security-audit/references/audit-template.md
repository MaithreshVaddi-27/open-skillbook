# API Contract & Security Audit Report Template

```markdown
# API Contract & Security Audit

- **Target:** `<routes, OpenAPI/GraphQL schema, or service directory>`
- **Mode:** `Audit (Read-Only) | Design | Review PR`
- **Auth & Consumer Scope:** `<JWT/Session/API Key | Public/Partner/Internal>`

---

## Findings by Severity

| Severity | Endpoint / Location (`file:line`) | Category | Confirmed Defect / Risk | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `<METHOD /path> (path:line)` | `<BOLA/IDOR | Mass Assignment | SSRF | Webhook Sig | Breaking Change | Pagination/Error>` | `<evidence>` | `<exact fix>` |

---

## Contract & Security Gate Summary
- **Object- & Function-Level AuthZ (`BOLA` / `BFLA`):** `PASS | FAIL | UNVERIFIED`
- **Allowlist Input Parsing & Safe Error Payloads (RFC 9457):** `PASS | FAIL | UNVERIFIED`
- **Idempotency, Rate Limits & Bounded Pagination:** `PASS | FAIL | UNVERIFIED`
- **Webhook Signature & SSRF Controls (if applicable):** `PASS | FAIL | N/A | UNVERIFIED`

---

## Verification Limits
- `<List any runtime integration tests, WAF/gateway rules, or DB RLS policies not observable from source code.>`
```
