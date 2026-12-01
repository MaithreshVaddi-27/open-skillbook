# OWASP API Security & Webhook Hardening

## 1. Critical Authorization & Input Checks (OWASP API Top 10)

| Risk | What to Inspect in Code | Mandatory Defense |
| :--- | :--- | :--- |
| **BOLA / IDOR (`API1`)** | Queries by `id` / `accountId` from path, query, or JSON body | Always scope DB queries by authenticated `actor.tenantId` / `actor.userId` (not just checking `isAuthenticated`). |
| **BFLA / Admin Escalation (`API5`)** | Admin/staff/billing endpoints | Enforce explicit role/capability check on every handler; default-deny if missing. |
| **Mass Assignment (`API3`)** | `Model.create(req.body)` or `{ ...input }` spread into DB update | Parse with strict allowlist schema (`Zod`, `Pydantic`, DTO) picking only permitted fields (`never` bind `role`, `isAdmin`, `balance`). |
| **Excessive Data Exposure (`API3`)** | Returning full ORM user/account objects | Project explicit response DTOs; omit password hashes, tokens, internal notes, and private PII. |
| **JWT & Refresh Session Flaws (`API2`)** | `jwt.decode` without verify, caller-chosen `alg`, unrotated refresh tokens | Enforce server-pinned algorithms, `iss`/`aud`/`exp` validation, hashed opaque refresh tokens, and atomic single-use rotation. |
| **CORS + Credential Leaks (`API8`)** | Dynamic `Access-Control-Allow-Origin` reflection or `*` with credentials | Match `Origin` against an exact static allowlist; never combine reflected origin with `Access-Control-Allow-Credentials: true`. |
| **Race Conditions (`TOCTOU`)** | Balance check -> sleep/network -> update without lock/condition | Use DB transactions, unique constraints, or conditional atomic updates (`WHERE balance >= amount`). |
| **SSRF (`API7`)** | Endpoints fetching user-supplied URLs (webhooks, avatars, imports) | Allow `https:` only, resolve DNS and block loopback/private/link-local/metadata IPs (`169.254.169.254`), disable open redirects, enforce timeouts/max bytes. |
| **Rate Limits & Resource Caps (`API4`)** | Login, OTP, search, export, AI-inference, upload endpoints | Enforce per-IP/per-user limits (`429` + `Retry-After`), body-size caps, and query `limit` caps. |

---

## 2. Webhook Producer & Consumer Security
- **Consumer (Receiving Webhooks):**
  1. Verify cryptographic HMAC signature over the **exact raw request bytes** using constant-time comparison (`hmac.compare_digest` / `crypto.timingSafeEqual`).
  2. Enforce timestamp tolerance window (e.g., `<= 5 minutes`) to prevent replay attacks.
  3. Store processed `event_id` for idempotent deduplication; return `2xx` fast and process heavy work asynchronously.
- **Producer (Sending Webhooks):**
  - Validate target URLs against SSRF private-IP rules at delivery time (protect against DNS rebinding), sign payloads with timestamp + HMAC header, and use bounded retries with exponential backoff.
