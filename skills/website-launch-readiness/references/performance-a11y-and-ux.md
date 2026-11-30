# Performance, WCAG 2.2 AA, Mobile UX, Errors, Links & CTAs (Domains 11–15, 19)

## Domain 11: Core Web Vitals & Performance

### Official Targets (75th Percentile Field / Lab Verification)
| Metric | Good | Needs Work | Poor | Primary Causes to Inspect |
| :--- | :---: | :---: | :---: | :--- |
| **LCP** (Largest Contentful Paint) | ≤ 2.5s | 2.5s – 4.0s | > 4.0s | Slow TTFB (>800ms), render-blocking CSS/JS, late-discovered or unoptimized LCP hero image, client-side fetch before hero render |
| **INP** (Interaction to Next Paint) | ≤ 200ms | 200ms – 500ms | > 500ms | Long main-thread JS tasks (>50ms), heavy hydration/third-party scripts, excessive DOM size, unthrottled event handlers |
| **CLS** (Cumulative Layout Shift) | ≤ 0.1 | 0.1 – 0.25 | > 0.25 | Images/embeds without `width`/`height`, late-loading web fonts causing FOUT/FOIT jump, dynamically injected banners above existing content |

### Static & Runtime Checks
- **Compression & Protocol:** Verify `Content-Encoding: br` (Brotli) or `gzip` on HTML/CSS/JS/SVG and HTTP/2 or HTTP/3 support.
- **Caching:** Immutable long-TTL `Cache-Control` (`public, max-age=31536000, immutable`) on content-hashed static assets; appropriate revalidation on HTML.
- **Fonts:** Subsetted `.woff2`, `font-display: swap` (or `optional`), preloaded only for critical above-fold weights.
- **JS/CSS Hygiene:** Tree-shaken bundles, route-level code splitting, `defer`/async non-critical third-party scripts; no unmeasured claims—label static findings as hypotheses until traced in Lighthouse/DevTools.

---

## Domain 12: WCAG 2.2 Level AA Contrast & Accessibility

### Mandatory Requirements to Verify
- **Contrast (SC 1.4.3 & 1.4.11):**
  - Normal text: **≥ 4.5:1** contrast ratio against effective background (including gradients/overlays).
  - Large text (≥ 18pt / 24px regular, or ≥ 14pt / 18.67px bold): **≥ 3:1**.
  - UI components & graphical objects (input borders, focus rings, active icons, charts): **≥ 3:1**.
  - Never rely on color alone for errors, links, or status indicators.
- **Target Size Minimum — WCAG 2.2 SC 2.5.8:** Interactive targets at least **24 × 24 CSS px** (unless spacing exception or inline prose link applies; recommend 44 × 44 px on mobile touch targets).
- **Keyboard & Focus (SC 2.1.1, 2.4.7, 2.4.11):**
  - Every interactive element reachable via `Tab` / `Shift+Tab`, operable via `Enter` / `Space`, no keyboard traps (`Escape` closes modals/drawers, focus returns to trigger).
  - Visible focus indicator (`:focus-visible` never suppressed with `outline: none` without replacement); sticky headers do not obscure focused elements (SC 2.4.11).
  - Include a working `"Skip to main content"` link as first focusable element.
- **Semantics & Landmarks:** Single logical `<main>`, `<header>`, `<nav>`, `<footer>`; sequential heading hierarchy (`h1` -> `h2` -> `h3`); native `<button>` / `<a href>` instead of clickable `<div>`/`<span>`; explicit `<label for="...">` on every form field; `prefers-reduced-motion` respected.

---

## Domain 13: Responsive & Mobile Usability

### Checks Across Viewports (375×812 Mobile, 768×1024 Tablet, 1440×900 Desktop)
- **Zero Horizontal Overflow:** `document.documentElement.scrollWidth <= window.innerWidth` at 375px and 320px (WCAG Reflow SC 1.4.10).
- **Readable Typography:** Body text ≥ 16px on mobile; comfortable measure (45–80 chars); no clipped or overlapping text when zoomed to 200%.
- **Touch & Mobile Patterns:** Mobile navigation menu opens/closes cleanly, sticky bars do not cover primary CTAs or cookie banners, and no intrusive full-screen mobile interstitials blocking initial content.
- **Cross-Browser / Device (`MANUAL`):** Verify Safari/WebKit, Chromium, and Firefox rendering (especially `100dvh` vs `100vh` mobile address-bar behavior and sticky positioning).

---

## Domain 14: Custom 404 & Error Handling

### Checks
- Request a guaranteed nonexistent URL (e.g., `/__launch-audit-404-check__`) and verify:
  - **True HTTP `404 Not Found` status code** (never a soft-404 `200 OK` unless static SPA host limitation is documented and mitigated with `noindex`).
  - Branded, helpful UI with clear message, navigation links back to home/key sections, and search or support contact.
- Verify `500` / error-boundary fallback pages (`error.tsx`, `500.html`) exist and **never leak stack traces, file paths, SQL errors, or environment details** in production.

---

## Domain 15: Broken Links & Navigation Validation

### Checks
- Extract internal `href`, `src`, anchor `#fragment`, `mailto:`, and `tel:` links from entry pages/sitemap.
- Verify internal routes resolve to HTTP `200` (flag `404`/`5xx` as `P1` failures; flag multi-hop redirect chains >1 hop for cleanup; verify hash `#id` targets exist in DOM).
- Verify external links politely with bounded `HEAD`/`GET` + rate delay; classify `403`/`429`/bot-challenged responses as **`UNVERIFIED` / `MANUAL`**, never falsely as broken `404`s.
- Confirm header navigation, mobile drawer, footer links, and breadcrumb trails work without dead ends or placeholder `#` links.

---

## Domain 19: Clear CTAs & Conversion Usability

### Checks (Evaluated Without Unfounded Lift Claims)
- **Above-the-Fold Clarity:** Within the initial 1440px and 375px viewports, a first-time visitor can immediately identify what the site/product does, who it serves, and the primary next action.
- **Primary vs. Secondary CTA Hierarchy:** One visually dominant primary CTA (clear action + value verb, e.g., `"Start Free Trial"` rather than vague `"Submit"`), with secondary actions visually subordinate.
- **No Friction or Dead Ends:** Primary CTA buttons link to live working destinations (not `#`, `coming soon`, or broken modals); pricing/plan promises match actual implemented features; trust signals (testimonials, security/refund terms, transparent pricing) sit near decision points.
- **Content Polish (`MANUAL`):** Zero `Lorem ipsum`, `TBD`, `example.com` emails, broken currency symbols, or placeholder stock names.
