# Sessions, Refresh Rotation, JWT & OAuth2/OIDC Playbook

## 1. Cookie & Session Security Rules
- **Flags:** Set `HttpOnly: true`, `Secure: true` (always in non-local HTTP over TLS), `SameSite: "lax"` (or `"strict"`), and prefer `__Host-session=` prefix (`Path=/`, no `Domain` attribute, requires `Secure`) to prevent subdomain cookie tossing.
- **Session Fixation Defense:** Regenerate/rotate the session identifier immediately after login, MFA verification, or password change; never bind an anonymous pre-login cookie ID to an authenticated session.
- **CSRF Defense:** `SameSite=Lax` does **not** protect `GET` endpoints that mutate state (keep `GET` strictly idempotent!) and can fail across sibling subdomains—pair state-changing browser cookie routes with `Origin`/`Sec-Fetch-Site` validation or anti-CSRF tokens.

---

## 2. JWT Validation & Refresh-Token Family Rotation

| Pitfall | How LLMs Break It | Required Code Defense |
| :--- | :--- | :--- |
| **`alg: none` / Key Confusion** | `jwt.decode(tok, key)` trusting header `alg` | Explicitly pass allowed `algorithms` list (`["EdDSA"]`, `["RS256"]`, or `["HS256"]`); never mix symmetric/asymmetric keys. |
| **Missing Claim Pinning** | Checking signature only, skipping `iss`/`aud`/`exp` | Pin `issuer`, `audience`, require `exp`/`iat`, and enforce small clock skew (`<= 60s`). |
| **Decoded Unverified Header Trust** | Reading `user_id` / `role` with signature checks disabled | Verify first; extract claims **only** from the verified return object. |
| **Plaintext Refresh Storage & Replay** | Storing raw refresh token in DB or deleting after async gap | Store `sha256(token)` + `family_id`; consume old token + insert successor inside **one atomic DB transaction**. If an already-used token replays, revoke the entire `family_id`. |

---

## 3. OAuth2 / OIDC Callback Checklist
1. Generate cryptographically random `state` (CSRF protection) and `PKCE` (`code_verifier` -> `S256` `code_challenge`), bound to the initiating browser session (`HttpOnly` short-lived cookie).
2. Send OIDC `nonce` and verify `id_token.nonce` matches the initiator's session nonce.
3. Validate redirect URIs by exact string match (no wildcard prefixes or open `?next=https://evil.com` redirects—restrict post-login redirect targets to relative `/paths` or an explicit allowlist).
4. **Prevent Pre-Hijack Account Takeover:** Never auto-merge an OAuth login into an existing account by email alone unless the provider asserts `email_verified: true` (or require existing credential confirmation).
