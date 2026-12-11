# Domain Audit Index & Tool Tiers

Canonical tables for `website-launch-readiness`. Load this file in Phase 2/3 when
classifying evidence tiers or executing the 25-domain audit. Severity floors are
defaults: a domain finding may be raised, never silently lowered, by local evidence.

## Tool tiers (highest available wins; unavailable tier ⇒ `BLOCKED`, never `PASS`)

| Tier | Capability | How to Run | Fallback if Unavailable |
| :--- | :--- | :--- | :--- |
| **1. Static FS** *(Always)* | File read, pattern search | Inspect HTML/JSX/templates, configs, headers, env schemas, `package.json`, `public/`, `.gitignore`. | Request pasted files/config snippets from user. |
| **2. Passive Probe** *(Optional CLI)* | Python 3.10+ stdlib or `curl`/`dig`/`openssl` | Run `<PY> <skill-dir>/scripts/preflight_probe.py` (`python3` on macOS/Linux, `py -3` or `python` on Windows) with `--repo .` and/or `--url https://... --json`, or `curl -I`, `openssl s_client`, `dig`/`Resolve-DnsName`. | Manual `curl` header/TLS/DNS checks or mark live checks `BLOCKED`. |
| **3. Rendered Browser** *(Optional)* | Playwright, Lighthouse CLI, or Browser DevTools | Inspect computed WCAG 2.2 AA contrast, 375px/768px/1440px overflow, 24×24px tap targets, LCP/INP/CLS, console errors, pre-consent cookies/storage. | Static CSS/HTML inspection; mark runtime checks `BLOCKED`/`MANUAL`. |

## The 25 domains

Read **only** the reference files needed for the site's surface and detected stack.
Never load every reference if a domain is `N/A`.

| # | Domain | Reference Guide | Primary Check Mode | Default Blocker Floor |
| :-: | :--- | :--- | :--- | :---: |
| 1 | Privacy policy & terms compliance | `references/privacy-legal-and-analytics.md` | Static + HTTP + Manual | `P0` / `P1` |
| 2 | Frontend secret exposure & secure config | `references/security-and-forms.md` | Static + HTTP + Probe | `P0` |
| 3 | HTTPS, TLS & security headers | `references/security-and-forms.md` | HTTP + TLS + Static | `P0` / `P1` |
| 4 | Cookie consent & jurisdiction privacy | `references/privacy-legal-and-analytics.md` | Browser + Static + Manual | `P0` / `P1` |
| 5 | SEO titles, descriptions & metadata | `references/seo-social-and-media.md` | Static + HTTP + Probe | `P1` |
| 6 | Open Graph & social preview images | `references/seo-social-and-media.md` | Static + HTTP + Probe | `P1` / `P2` |
| 7 | Favicons & application icons | `references/seo-social-and-media.md` | Static + HTTP + Probe | `P2` |
| 8 | XML sitemap & `robots.txt` | `references/seo-social-and-media.md` | Static + HTTP + Probe | `P1` |
| 9 | Image accessibility & alt text | `references/seo-social-and-media.md` | Static + Browser/DOM | `P1` |
| 10 | Image compression & modern formats | `references/seo-social-and-media.md` | Static + Browser/HTTP | `P2` |
| 11 | Core Web Vitals & performance | `references/performance-a11y-and-ux.md` | Browser/Lighthouse + Static | `P1` / `P2` |
| 12 | WCAG 2.2 AA contrast & accessibility | `references/performance-a11y-and-ux.md` | Browser + Static | `P0` / `P1` |
| 13 | Responsive & mobile usability | `references/performance-a11y-and-ux.md` | Browser (375px+) + Static | `P1` |
| 14 | Custom 404 & error handling | `references/performance-a11y-and-ux.md` | HTTP + Static | `P1` |
| 15 | Broken links & navigation validation | `references/performance-a11y-and-ux.md` | Probe/Crawl + Static | `P1` |
| 16 | Form validation & secure input handling | `references/security-and-forms.md` | Static + Browser/HTTP | `P0` / `P1` |
| 17 | Spam, bot & abuse protection | `references/security-and-forms.md` | Static + HTTP + Manual | `P1` |
| 18 | Privacy-conscious analytics | `references/privacy-legal-and-analytics.md` | Static + Browser + Manual | `P1` / `P2` |
| 19 | Clear CTAs & conversion usability | `references/performance-a11y-and-ux.md` | Browser + Static + Manual | `P1` / `P2` |
| 20 | Deployment, domain, DNS & prod config | `references/dns-deployment-and-ops.md` | DNS + Static + Manual | `P0` / `P1` |
| 21 | Indexing controls, canonicals & JSON-LD | `references/seo-social-and-media.md` | HTTP + Static | `P0` (`noindex`) |
| 22 | Email auth (SPF/DKIM/DMARC) & CAA DNS | `references/dns-deployment-and-ops.md` | DNS + Manual | `P1` |
| 23 | Monitoring, error tracking & source maps | `references/dns-deployment-and-ops.md` | Static + HTTP + Manual | `P1` |
| 24 | Payments, webhooks, backups & rollback | `references/dns-deployment-and-ops.md` | Static + Manual | `P0` / `P1` |
| 25 | Dependency CVEs, SRI & asset licensing | `references/security-and-forms.md` | Static + CLI + Manual | `P1` |
