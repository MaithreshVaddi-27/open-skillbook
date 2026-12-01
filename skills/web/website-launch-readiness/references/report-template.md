# Launch Readiness Audit Report Template

Use this exact structure when presenting findings. Keep findings concise, evidence-grounded, and strictly free of raw secrets.

---

```markdown
# Website Launch Readiness Audit

- **Target:** `<repo path and/or https:// URL>`
- **Detected Stack:** `<framework, hosting, database/auth, payment, analytics>`
- **Jurisdiction Scope:** `<stated target markets OR Unknown (evaluated EU/UK + US/CCPA baselines)>`
- **Audit Scope & Tools Used:** `<Static FS | preflight_probe.py | curl/dig/openssl | Playwright/Lighthouse | Untested surfaces>`
- **Launch Verdict:** **`GO` | `CONDITIONAL` | `NO-GO`**

---

## Executive Summary
- **Gate Counts:** `P0` Blockers: `N` | `P1` High: `N` | `P2` Medium: `N` | `P3` Advisory: `N`
- **Coverage Counts:** `PASS`: `N` | `FAIL`: `N` | `BLOCKED`: `N` | `MANUAL`: `N` | `N/A`: `N`
- **Key Blockers:** <1–3 sentence summary of what prevents or conditions launch>

---

## Prioritized Findings (FAIL / Risk)

### P0 — Launch Blockers
- **[Domain # — Title]** (`Confirmed Fact` | `Static Hypothesis`)
  - **Evidence:** `<file:line, HTTP status/header, DNS record, or DOM selector — NEVER print raw secrets>`
  - **Impact:** `<Concrete security, legal, availability, or revenue risk>`
  - **Remediation:** `<Exact code/config change or owner action>`

### P1 — High Priority
- ...

### P2 — Medium / P3 — Advisory
- ...

---

## 25-Domain Scorecard

| # | Domain | Status | Severity | Mode | Evidence / Notes |
| :-: | :--- | :---: | :---: | :--- | :--- |
| 1 | Privacy policy & terms compliance | PASS/FAIL/BLOCKED/MANUAL/N/A | -/P0..P3 | Static/HTTP/Manual | ... |
| 2 | Frontend secret exposure & secure config | ... | ... | ... | ... |
| 3 | HTTPS, TLS & security headers | ... | ... | ... | ... |
| 4 | Cookie consent & jurisdiction privacy | ... | ... | ... | ... |
| 5 | SEO titles, descriptions & metadata | ... | ... | ... | ... |
| 6 | Open Graph & social preview images | ... | ... | ... | ... |
| 7 | Favicons & application icons | ... | ... | ... | ... |
| 8 | XML sitemap & robots.txt | ... | ... | ... | ... |
| 9 | Image accessibility & alt text | ... | ... | ... | ... |
| 10 | Image compression & modern formats | ... | ... | ... | ... |
| 11 | Core Web Vitals & performance | ... | ... | ... | ... |
| 12 | WCAG 2.2 AA contrast & accessibility | ... | ... | ... | ... |
| 13 | Responsive & mobile usability | ... | ... | ... | ... |
| 14 | Custom 404 & error handling | ... | ... | ... | ... |
| 15 | Broken links & navigation validation | ... | ... | ... | ... |
| 16 | Form validation & secure input handling | ... | ... | ... | ... |
| 17 | Spam, bot & abuse protection | ... | ... | ... | ... |
| 18 | Privacy-conscious analytics | ... | ... | ... | ... |
| 19 | Clear CTAs & conversion usability | ... | ... | ... | ... |
| 20 | Deployment, domain, DNS & prod config | ... | ... | ... | ... |
| 21 | Indexing controls, canonicals & JSON-LD | ... | ... | ... | ... |
| 22 | Email auth (SPF/DKIM/DMARC) & CAA DNS | ... | ... | ... | ... |
| 23 | Monitoring, error tracking & source maps | ... | ... | ... | ... |
| 24 | Payments, webhooks, backups & rollback | ... | ... | ... | ... |
| 25 | Dependency CVEs, SRI & asset licensing | ... | ... | ... | ... |

---

## Owner & Ops Manual Action Checklist
1. [ ] **Credentials & Access:** `<rotate any exposed key; verify prod API/payment keys>`
2. [ ] **Legal & Privacy Review:** `<counsel/owner sign-off on Privacy Policy, Terms, jurisdiction consent rules, DPAs>`
3. [ ] **DNS & Mail Auth:** `<verify A/AAAA/CNAME, SPF, DKIM, DMARC, CAA, TLS renewal>`
4. [ ] **Runtime & Disaster Recovery:** `<run Lighthouse/mobile/screen-reader checks if BLOCKED; verify backup restore & rollback>`

---

## Verification Limits & Untested Surfaces
- `<Explicitly list every BLOCKED check, missing tool/browser, bot-protected URL (403/429), or unverified jurisdiction assumption. Note: Privacy/legal checks assess technical alignment only and do not constitute legal advice.>`
```
