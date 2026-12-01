# Multi-Tenant RBAC, Credentials & Anti-Enumeration

## 1. Multi-Tenant RBAC / Object AuthZ Rules
- **Tenant Boundary First (`BOLA` / Cross-Tenant Escalation):**
  - Wrong: `if user.role == "admin": return db.get_invoice(invoice_id)`
  - Right: `return db.get_invoice(invoice_id, tenant_id=actor.tenant_id)` after confirming `actor` holds `invoice:read` within `actor.tenant_id`.
- **Re-Check Live DB Permissions on Sensitive Flows:** JWTs are stateless until expiry. For billing changes, role grants, API-key creation, password change, or token refresh, verify live user/membership status (`not disabled`, current role, token `iat >= user.sessions_revoked_at`).
- **Default-Deny Middleware:** Enforce auth on routes by default and opt out public endpoints explicitly (`/healthz`, `/auth/login`), rather than sprinkling auth decorators manually where one missed route exposes data.

---

## 2. Password Hashing, API Keys & Secret Hygiene
- **Passwords:** Use `Argon2id` (first choice), `scrypt`, or `bcrypt` (`work >= 12` for bcrypt, remembering bcrypt's 72-byte input cap—pre-hash or reject >72 bytes safely). Never use `SHA-256`/`MD5` for passwords.
- **API Keys & Reset/Magic-Link Tokens:** Generate `>= 256` bits from CSPRNG (`secrets.token_urlsafe(32)` / `crypto.randomBytes(32)`), show plaintext **once** at creation, store only `SHA-256(key)`, expire reset/magic tokens (`<= 15m`), and invalidate on first use.
- **Constant-Time Verification:** Always compare digests/signatures/HMACs using `hmac.compare_digest` / `crypto.timingSafeEqual` (never `==` / `===`).

---

## 3. Anti-Enumeration & Brute-Force Defenses
- Return identical status codes and messages for login failures (`"Invalid email or password"`) and password resets (`"If an account matches that address, reset instructions were sent"`).
- Avoid skipping password hashing altogether on nonexistent email addresses when timing side channels matter (compare against a dummy hash or equalize work).
- Enforce per-IP + per-account rate limiting/backoff on login, OTP, MFA, and password-reset endpoints (`429 Too Many Requests` + `Retry-After`), and cap OTP validity attempts (`<= 5` tries).
