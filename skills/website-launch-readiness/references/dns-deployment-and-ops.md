# DNS, Deployment, Monitoring, Backups & Payments (Domains 20, 22, 23, 24)

## Domain 20: Deployment, Domain, DNS & Production Configuration

### DNS & Routing Verification (`dig` / `nslookup` / Provider Dashboard)
- **Apex & `www` Resolution:** Both `example.com` (`A`/`AAAA`/`ALIAS`) and `www.example.com` (`CNAME`/`A`) resolve to production edge/origin, with canonical `301`/`308` redirect between them (avoid duplicate indexing on both hosts).
- **Trailing Slash & Case Consistency:** Redirect rules align with `<link rel="canonical">` and `sitemap.xml` URLs.
- **TTL Strategy (`MANUAL`):** Lower DNS TTL (e.g., 300s) before cutover; raise after stable launch.

### Production Environment & Build Config
- **Environment Parity:** Production env vars point to production databases, APIs, Stripe `live` keys, production OAuth redirect URIs (`https://prod-domain/callback`), and production `SITE_URL`/`NEXT_PUBLIC_SITE_URL` (no `localhost` or `*.vercel.app` / `*.netlify.app` leaks in links, auth redirects, or emails).
- **Framework Build Checks:** Production build succeeds cleanly (`npm run build` / framework equivalent), `NODE_ENV=production`, dev-only routes/mock logins disabled, and `www`/preview domains gated or `noindex`.
- **Caching & Headers on Hosting:** Verify platform config (`vercel.json`, `netlify.toml`, `_headers`, `next.config.*`, `nginx.conf`) matches live HTTP response headers.

---

## Domain 22 *(Added)*: Email Authentication & Certificate Governance

If the domain sends transactional, auth, or contact-form emails (or even if it does not send mail, to prevent spoofing):

| Record | Purpose | What to Check (`dig TXT` / `dig CAA`) |
| :--- | :--- | :--- |
| **SPF** | Authorizes sending IPs/providers | `v=spf1 include:<provider> ~all` (or `-all`; if domain sends zero mail, `v=spf1 -all`); stay within 10-DNS-lookup SPF limit. |
| **DKIM** | Cryptographic email signing | Provider selector TXT/CNAME record active (e.g., `selector._domainkey.example.com`) and verified in mail provider dashboard. |
| **DMARC** | Spoofing policy & reporting | `_dmarc.example.com` TXT record (`v=DMARC1; p=none; rua=mailto:...` initially, progressing to `p=quarantine` or `p=reject`). |
| **CAA** | Restricts TLS certificate issuance | `example.com CAA 0 issue "letsencrypt.org"` (or active CA/CDN issuers such as `pki.goog`, `digicert.com`). |

### Severity Floor
- **`P1` High:** Missing SPF/DKIM/DMARC on a site sending signup, password-reset, or order emails (high spam-folder / spoofing risk).
- **`P2` Medium:** Missing CAA record or missing DMARC on non-mail marketing domain.

---

## Domain 23 *(Added)*: Monitoring, Error Tracking & Source Map Hygiene

### Checks
- **Production Error Tracking:** Frontend and backend exception monitoring configured (e.g., Sentry, Datadog, Rollbar, Logtail) with release/commit tagging, source map upload to tracker (private), and PII scrubbing enabled (`MANUAL` dashboard verification).
- **Source Map Exposure Check:** Verify `*.js.map` files are **not** publicly downloadable on the live origin (`curl -sI` on `bundle.js.map` returns `404`/`403`, not `200`) unless intentionally open-source.
- **Uptime & Synthetic Alerts (`MANUAL`):** External uptime monitor configured for homepage + critical `/api/health` endpoint with alert routing (email/Slack/PagerDuty).
- **Console & Debug Hygiene:** Zero `console.log` debug dumps containing state/tokens, zero unhandled runtime console errors or failed network `4xx`/`5xx` requests on key public routes.

---

## Domain 24 *(Added)*: Payments, Webhooks, Backups & Rollback

### Payments & Webhooks (If E-Commerce / SaaS Billing Present)
- Confirm live keys (`pk_live_` client, `sk_live_` server-only) and live price/product IDs—zero `test` or sandbox keys in production (`P0` Blocker).
- Verify webhook endpoint uses cryptographic signature verification (`whsec_` server-side raw body check), handles idempotency/retries, and returns `2xx` cleanly.
- Confirm real `$1`/test-coupon live checkout smoke test is scheduled by owner (`MANUAL`).

### Backups & Rollback Readiness (`MANUAL` / Repo Config)
- **Database & Storage Backups:** Automated daily backups enabled, stored offsite/cross-region, and **at least one restore test verified** prior to launch.
- **Database Migrations:** Forward-compatible schema migrations verified against production state; no destructive unreviewed migrations queued.
- **Rollback Plan:** Documented instant rollback path (host deployment promotion/revert, feature-flag kill switch, DNS revert) and defined rollback triggers (error rate / latency thresholds).
