# Security, Headers, Forms & Supply Chain (Domains 2, 3, 16, 17, 25)

## Domain 2: Frontend Secret Exposure & Secure Config

### Automated / Static Checks
- Scan tracked files and build/bundle output for `.env*` files, private keys (`-----BEGIN ... PRIVATE KEY-----`), and provider secret patterns (`sk_live_`, `rk_live_`, `whsec_`, `sk-ant-`, `sk-proj-`, `AKIA`/`ASIA`, `ghp_`/`github_pat_`, `xox[abposr]-`, `SG.`, `sb_secret_`, Supabase JWTs with `"role":"service_role"`).
- Check public-prefix env vars (`NEXT_PUBLIC_*`, `VITE_*`, `PUBLIC_*`, `REACT_APP_*`, `NUXT_PUBLIC_*`) to confirm **no** secret/admin/database-admin keys are exposed to the browser.
- Distinguish intentionally public keys (Stripe `pk_live_`, Supabase `anon` key with RLS, Firebase web API key with security rules, Google Maps key with HTTP referrer restriction) from secret keys.
- Verify public static directories (`public/`, `static/`, `dist/`) and live root do not expose `.env`, `.git/HEAD`, `docker-compose.yml`, or unredacted config files.
- **SPA Catch-All Guard:** Compare candidate exposed-file probes against a known nonexistent path (`/__nonexistent_check__`) by status code, `Content-Type`, and body structure so SPA HTML fallbacks are not falsely reported as exposed files.

### Severity & Remediation
- **`P0` Blocker:** Any live secret key, private key, service-role JWT, or committed `.env` with production credentials.
- **Remediation:** Move calls to server-side routes/functions; **rotate the exposed credential immediately** (deleting from git/code does not un-expose a deployed or committed key); verify `.gitignore` excludes `.env*` (except `.env.example` with placeholders).

---

## Domain 3: HTTPS, TLS & Security Headers

### Automated / HTTP Checks
- Confirm `http://` redirects cleanly (`301`/`308`) to `https://` without redirect loops or mixed-content (`http://` scripts, styles, images, iframes) in HTML.
- Verify TLS certificate validity, expiration (>14 days remaining), SAN match, and TLS 1.2/1.3 (`openssl s_client -connect <host>:443 -servername <host>`).
- Inspect HTTP response headers (`curl -sI https://<host>/`):

| Header | Target Baseline | Severity if Missing/Weak |
| :--- | :--- | :--- |
| `Strict-Transport-Security` | `max-age=63072000; includeSubDomains` (add `preload` only after confirming all subdomains support HTTPS) | `P1` on prod |
| `Content-Security-Policy` | Restrictive `default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'` (or explicit frame origin); prefer nonces/hashes over `'unsafe-inline'` | `P1` (or `P2` if Report-Only staged) |
| `X-Content-Type-Options` | `nosniff` | `P1` |
| `X-Frame-Options` / `frame-ancestors` | `DENY` or `SAMEORIGIN` (unless intentionally embeddable) | `P1` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` or `no-referrer` | `P2` |
| `Permissions-Policy` | Explicit opt-out of unused sensors (`camera=(), microphone=(), geolocation=()`) | `P2` |
| `Set-Cookie` (if auth/session) | `Secure; HttpOnly; SameSite=Lax` (or `Strict`) | `P0` if session cookie lacks `Secure`/`HttpOnly` |

### Stack-Aware Remediation
- **Vercel:** `headers` array in `vercel.json` or `next.config.*` `async headers()`.
- **Netlify / Cloudflare Pages:** `public/_headers` or `netlify.toml` `[[headers]]`.
- **Nginx / Caddy / Express:** `add_header ... always;` (Nginx), `helmet()` middleware (Express/Node).

---

## Domain 16: Form Validation & Secure Input Handling

### Static & Runtime Checks
- **Server-Side Allowlist Validation:** Never rely solely on HTML5 (`required`, `type="email"`, `pattern`) or client-side schemas; confirm backend/serverless handlers validate types, lengths, bounds, and allowed values (e.g., Zod/Valibot/Pydantic) and enforce request payload size limits.
- **CSRF Protection:** Cookie-authenticated state-changing forms (`POST`/`PUT`/`DELETE`) require CSRF tokens or `SameSite=Lax`/`Strict` + Origin/Referer verification.
- **XSS & Output Safety:** Search for dangerous DOM sinks (`dangerouslySetInnerHTML`, `innerHTML`, `v-html`, `{@html}`, `document.write`) handling user-submitted fields; require escaping or allowlist sanitization (e.g., DOMPurify).
- **File Uploads (if present):** Verify MIME + magic-byte validation, file size caps, randomized storage filenames, and non-executable storage/serving (`Content-Disposition: attachment` or isolated CDN bucket).
- **Accessible Client Feedback:** Inline errors bound via `aria-describedby` / `aria-invalid`, double-submit button lock during pending requests, and clear server failure recovery without clearing user input.

### Severity Floor
- **`P0` Blocker:** Unvalidated SQL/command/template sink, missing auth/CSRF on sensitive account/payment mutations, or raw unescaped user HTML rendering.
- **`P1` High:** Client-only validation on public lead/contact/signup endpoints, missing payload size limits, or silent submission failures.

---

## Domain 17: Spam, Bot & Abuse Protection

### Checks (Public Forms, Auth, Search, AI/Compute Endpoints)
- **Challenge Verification:** Public forms/auth/AI endpoints use frictionless bot defense (e.g., Cloudflare Turnstile, hCaptcha, reCAPTCHA) **verified server-side** (e.g., Turnstile `siteverify` API) before processing or sending email—never client-only widget checks.
- **Honeypot & Timing Trap (Low-Friction Layer):** Optional off-screen hidden field (`tabindex="-1"`, `autocomplete="off"`, `aria-hidden="true"`) rejected server-side if populated.
- **Rate Limiting:** Per-IP / per-user / per-endpoint rate limits on login, signup, password reset, contact forms, and expensive compute/AI routes, returning HTTP `429` with `Retry-After`.
- **WAF / Edge Rules:** Verify provider edge protections (Cloudflare WAF, Vercel Attack Challenge Mode, AWS WAF) for high-traffic or billing-sensitive apps.

### Severity Floor
- **`P1` High:** Unprotected public email-sending, SMS/OTP, signup, or paid AI-inference endpoint with no rate limit or bot verification (financial/abuse risk).

---

## Domain 25: Dependency CVEs, SRI & Asset Licensing

### Checks
- Inspect lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `uv.lock`, `Gemfile.lock`) and run ecosystem audit (`npm audit --audit-level=high`, `pip-audit`, etc.) where tooling permits.
- Inventory external `<script>` / `<link>` tags loaded from third-party CDNs; verify `integrity="sha384-..."` + `crossorigin="anonymous"` (SRI) for static third-party libraries where compatible.
- Confirm fonts, stock photos, icons, and open-source code snippets have valid production/commercial licenses (`MANUAL` owner confirmation).
