# Auth, Session & Multi-Tenant RBAC Audit Template

```markdown
# Auth, Session & Access-Control Audit Report

- **Target:** `<auth routes, JWT/session middleware, OAuth callbacks, RBAC guards>`
- **Mode:** `Audit (Read-Only) | Design | Harden`
- **Verification Tool:** `<scripts/audit_auth.py | Integration Tests | Static Review>`

---

## Critical Account-Takeover & AuthZ Defects (`P0` / `P1`)

| Severity | Location (`file:line`) | Risk Class | Observed Evidence | Required Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<JWT Bypass / Session Fixation / OAuth Account Link / Cross-Tenant RBAC / Refresh Replay>` | `<snippet>` | `<deterministic fix>` |

---

## Identity & Access Scorecard

| Control | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Limits |
| :--- | :---: | :--- |
| Session Regeneration on Login/Privilege Change & Cookie Flags | `<status>` | `<HttpOnly, Secure, SameSite, __Host-, CSRF>` |
| JWT Signature, Pinned `alg`, `iss`/`aud`/`exp` Validation | `<status>` | `<server-pinned verify>` |
| Atomic Refresh-Token Rotation + Reuse Family Revocation | `<status>` | `<hashed storage + TX swap>` |
| OAuth2/OIDC `PKCE (S256)`, `state`, `nonce` & `email_verified` | `<status>` | `<redirect allowlist>` |
| Tenant-Scoped Object AuthZ (`tenant_id` / Default-Deny) | `<status>` | `<handler + DB filter>` |
| Password/Token Hashing (`Argon2id`/`SHA-256`) & Constant-Time Compare | `<status>` | `<anti-enumeration + rate limits>` |
```
