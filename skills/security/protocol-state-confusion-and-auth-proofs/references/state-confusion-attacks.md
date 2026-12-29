# Protocol State Confusion Attacks

## 1. OAuth2 / OIDC Mix-Up (RFC 9207)
When a client integrates multiple authorization servers (AS-A honest, AS-B attacker-controlled):
- Attacker tricks the client into starting a flow with AS-A, swapping the `authorization_endpoint` or callback target so the client sends AS-A's `code` to AS-B's `token_endpoint`.
- **Fix:** Bind `expected_issuer` in the session before redirecting; require the callback `iss` parameter (RFC 9207) to match `expected_issuer` strictly, AND bind `state` to the session, AND enforce `S256` PKCE.

## 2. WebAuthn / Passkey Relay & Replay
Verify ALL of:
- Single-use random `challenge` (`>= 16` bytes CSPRNG) deleted atomically upon verification.
- Exact `clientDataJSON.origin` match against expected RP origin allowlist.
- `SHA-256(rpId)` equality with `authenticatorData.rpIdHash`.
- `UP` (User Present) flag set (`UV` when MFA/passwordless required).
- Monotonic `signCount` regression alert (cloning signal, handling devices that always emit `0`).

## 3. SAML XML Signature Wrapping (XSW1–XSW8)
- Validating a signature on `<Assertion id="good">` and then calling `doc.getElementsByTagName("NameID")[0]` allows an attacker to inject an unsigned `<Assertion>` earlier in the DOM.
- **Fix:** Parse exclusively from the exact XML node referenced by the verified `<Reference URI="#...">` ID after rejecting duplicate IDs, DTDs, and XML comments inside text nodes.

## 4. JWT Key-Source Confusion (`kid`, `jku`, `x5u`)
- Never fetch `jku` or `x5u` URLs from an unverified JWT header (SSRF + attacker-hosted key swap).
- Never pass `kid` into `open(f"/keys/{kid}")` or raw SQL.
- Pin allowed `alg` per key entry on the server; reject `alg: none` and HS256-with-RSA-public-key confusion.
