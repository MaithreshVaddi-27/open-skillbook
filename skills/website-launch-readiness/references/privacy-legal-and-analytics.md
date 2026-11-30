# Privacy, Legal Notices, Cookies & Analytics (Domains 1, 4, 18)

> **Non-Legal-Advice Boundary:** Technical audits verify that disclosures, consent gates, and browser storage match actual code behavior. Only the site owner and qualified legal counsel can determine final legal sufficiency for specific jurisdictions.

---

## Domain 1: Privacy Policy & Terms Compliance

### Code-Grounded Verification Workflow
1. **Inventory Actual Data Flows First:** Inspect forms, auth providers, database schemas, outbound API calls, analytics/chat/error SDKs, embedded AI model calls, and CSP `connect-src`/`script-src` origins.
2. **Verify Public Accessibility:**
   - Dedicated routes (e.g., `/privacy`, `/terms`) return HTTP `200`, require no login/session, and are linked in the global footer and at sign-up/checkout/lead-capture points.
   - Pages display a real `Last Updated` / effective date and a **working contact email** (do not publish an unconfigured mailbox).
3. **Drift & Truthfulness Check:**
   - Every third-party processor, cookie, and data category observed in code must be disclosed in the policy.
   - No promised deletion/retention SLA (e.g., "deleted after 30 days") unless an automated retention job or documented manual process actually exists.
   - If the site sells or offers paid/data-monetized consumer services into the EU/UK, confirm operator legal entity identity, registered/operating address, email, and required consumer phone/contact details (`MANUAL` owner verification).
4. **Express Consent at Account Creation / Checkout:** Sign-up and checkout flows require affirmative acceptance (or clear notice per jurisdiction/counsel) with links to current Terms and Privacy Policy.

### Severity Floor
- **`P0` Blocker:** Collecting PII, payments, or account signups with broken/missing Privacy Policy or Terms links, or false claims contradicting code (e.g., claiming "no third-party tracking" while loading ad pixels).
- **`P1` High:** Missing effective date, non-working contact address, or undocumented third-party data recipients.

---

## Domain 4: Cookie Consent & Jurisdiction Matrix

Never apply a one-size-fits-all banner rule. Evaluate against the user's stated target markets (or both regimes if global/unknown):

| Regime | Consent Model | Mandatory Technical Behavior | What to Verify |
| :--- | :--- | :--- | :--- |
| **EU / UK** *(GDPR + ePrivacy)* | **Prior Opt-In** | Non-essential cookies, analytics cookies, ad pixels, and tracking tags **must not load or fire** until the visitor affirmatively accepts. | 1. Inspect network requests & browser storage (`cookies`, `localStorage`, `sessionStorage`, `IndexedDB`) on initial cold load *before* clicking anything.<br>2. Confirm "Reject All" is as prominent and easy as "Accept All" (no dark patterns/pre-checked boxes).<br>3. Confirm granular category toggles and a persistent footer link to withdraw/change consent. |
| **US — California & State Privacy Laws** *(CCPA/CPRA, CO, CT, TX, etc.)* | **Opt-Out + Notice** | Notice at or before collection; clear *"Do Not Sell or Share My Personal Information"* / *"Your Privacy Choices"* footer link when selling/sharing data (including cross-context behavioral ads). | 1. Confirm presence of privacy choices opt-out mechanism where ad-tech/sharing occurs.<br>2. **Global Privacy Control (GPC):** Verify site honors HTTP `Sec-GPC: 1` and `navigator.globalPrivacyControl === true` automatically by suppressing sale/sharing/ad pixels without requiring manual banner clicks. |
| **Cookieless / Strictly Essential Only** | **Minimal Footprint** | No non-essential cookies or cross-site tracking IDs; only strictly necessary session/CSRF/security cookies (`HttpOnly`, `Secure`, `SameSite`). | Confirm zero non-essential cookies/IDs in browser storage and verify with owner/counsel whether local ePrivacy rules still require notice for any client telemetry. |

### Severity Floor
- **`P0` Blocker:** EU/UK-targeted site dropping marketing/analytics cookies or firing ad pixels *before* affirmative opt-in, or ignoring `Sec-GPC: 1` / missing opt-out where CCPA/CPRA sharing applies.
- **`P1` High:** Missing "Reject All" parity, broken preference center/withdrawal link, or undocumented cookies in policy.

---

## Domain 18: Privacy-Conscious Analytics

### Checks
- **Tool & Data Minimization:** Prefer privacy-conscious options (Plausible, Fathom, Umami, self-hosted Matomo cookieless, or strictly configured GA4/PostHog with IP anonymization, disabled ad-personalization/signals unless consented, and zero PII in URLs/events).
- **No PII Leakage in Telemetry:** Verify emails, names, phone numbers, tokens, or form inputs are never sent in page URL query strings, UTM parameters, custom analytics events, or session-replay DOM captures (confirm input masking on replay tools).
- **Consent Mode / Gating:** If using GA4/GTM/Meta Pixel/Clarity, verify Google Consent Mode / tag-manager blocking prevents storage/cookies before consent in opt-in jurisdictions.
- **Production Isolation:** Confirm analytics IDs point to production properties (not staging/dev) and localhost/preview traffic is excluded or filtered.
- **Event Verification (`MANUAL` / Browser):** Verify pageviews and core conversion events fire once (no duplicate double-counting in React StrictMode/SPA route transitions).

### Severity Floor
- **`P1` High:** Analytics or session replay capturing unmasked PII/passwords/tokens, or firing unconsented trackers in an opt-in region.
- **`P2` Medium:** Missing conversion tracking on primary CTAs, duplicate pageview firing, or dev analytics ID left in prod.
