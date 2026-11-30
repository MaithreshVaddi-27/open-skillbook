# SEO, Social Previews, Favicons, Crawling & Media (Domains 5–10, 21)

## Domain 5: SEO Titles, Descriptions & Metadata

### Checks
- **Unique `<title>` per indexable route:** Descriptive, front-loaded intent, consistent brand suffix, concise (~50–60 chars guideline; avoid truncation clutter), no placeholder text (`Create Next App`, `Vite App`, `Document`).
- **Unique `<meta name="description">`:** Plain-text page summary (~120–160 chars guideline), no duplicate sitewide copy-paste across distinct landing/product pages.
- **Viewport & Charset:** `<meta charset="UTF-8">` early in `<head>` and `<meta name="viewport" content="width=device-width, initial-scale=1">` (never set `user-scalable=no` or `maximum-scale=1`).
- **Document Language:** `<html lang="...">` matches actual page language.
- **SSR / Crawler Visibility:** Confirm metadata renders in initial server HTML (`curl -s`), not injected solely client-side via `useEffect`.

---

## Domain 6: Open Graph & Social Preview Images

### Checks
- Required tags present in initial HTML on shareable routes:
  - `og:type` (`website` or `article`), `og:title`, `og:description`, `og:url` (matching canonical), `og:site_name`
  - `og:image`, `og:image:width` (`1200`), `og:image:height` (`630`), `og:image:alt`
  - `twitter:card` (`summary_large_image` for rich previews), `twitter:title`, `twitter:description`, `twitter:image`
- **Absolute HTTPS URLs:** `og:image` and `og:url` must be absolute `https://...` URLs (set `metadataBase` in Next.js or canonical site origin in builders)—relative `/og.png` breaks many unfurlers.
- **Image Asset Verification:** Fetch `og:image` URL and verify HTTP `200`, valid image `Content-Type` (`image/jpeg`, `image/png`, or `image/webp`—avoid SVG for `og:image`), size < 1 MB safest for WhatsApp/messaging apps (max 8 MB Meta), 1200×630px (1.91:1) with key text/logo inside ~1080×600px safe zone, and **not blocked by `robots.txt`**.

---

## Domain 7: Favicons & Application Icons

### Checks (Google Search Central + Modern Browsers)
- `<link rel="icon">` present in `<head>` and reachable with HTTP `200`.
- **Google Search Eligibility:** At least one square icon whose dimensions are a **multiple of 48px** (`48×48`, `96×96`, `144×144`) or a valid `favicon.svg` (`type="image/svg+xml"`), on a stable crawlable URL (not blocked by `robots.txt`).
- **Apple & PWA Surfaces:**
  - `/apple-touch-icon.png` (`180×180`) linked via `<link rel="apple-touch-icon" href="/apple-touch-icon.png">`.
  - `site.webmanifest` (or `manifest.json`) valid JSON with `name`, `short_name`, `192×192` and `512×512` PNG icons (`purpose: "any"`, plus separate verified `maskable` icon only if safe-zone padded), `theme_color`, and `display`.
  - Legacy `/favicon.ico` present at root (16/32/48px multi-size) for fallback requests.

---

## Domain 8: XML Sitemap & `robots.txt`

### `robots.txt` Checks (`/robots.txt`)
- Reachable at domain root (`200`, `text/plain`), valid case-sensitive directives (`User-agent`, `Allow`, `Disallow`, `Sitemap`).
- **Staging vs. Prod Guard:** Production must **not** contain `Disallow: /`; staging/preview environments should block crawlers or enforce auth/`noindex`.
- Contains `Sitemap: https://<canonical-domain>/sitemap.xml` (absolute URL).
- Never rely on `robots.txt` to hide confidential URLs—sensitive routes require authentication and/or `noindex`.

### XML Sitemap Checks (`/sitemap.xml`)
- Valid UTF-8 XML (`<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">` or `<sitemapindex>`), ≤ 50,000 URLs and ≤ 50 MB uncompressed per file.
- Contains **only** canonical, indexable `200 OK` production URLs (no `localhost`, preview domains, `noindex` pages, `3xx` redirects, or `404`s).
- `<lastmod>` uses valid W3C Datetime (`YYYY-MM-DD`) reflecting real content updates (not fake build timestamps if avoidable).

---

## Domain 9: Image Accessibility & Alt Text

### Checks
- Every `<img>` has an `alt` attribute (`alt` missing = `P1` WCAG fail).
- Informative/editorial images have concise, context-relevant descriptions (not `"image1.png"`, `"photo"`, or keyword stuffing).
- Functional images (inside links/buttons with no visible text) describe the action/destination (e.g., `"Acme Home"`, `"Close modal"`).
- Purely decorative images/icons use `alt=""` and `aria-hidden="true"` so screen readers skip them.
- Complex charts/diagrams have adjacent summary text or linked long descriptions.

---

## Domain 10: Image Compression & Modern Formats

### Checks
- **Modern Formats:** Raster photos/illustrations served as **AVIF** or **WebP** (`<picture>` fallback or framework optimizer like `next/image`, `@astrojs/image`, Cloudflare Images). Avoid unoptimized multi-MB PNGs for photos or bloated animated GIFs (prefer `<video>` / WebM).
- **Responsive Sizing (`srcset` & `sizes`):** Serve appropriately scaled widths so mobile viewports do not download 2400px desktop assets.
- **Explicit Dimensions:** Set `width` and `height` attributes (or CSS `aspect-ratio`) on every `<img>`/`<video>` to prevent CLS.
- **Loading Priority:**
  - Hero / LCP image: `loading="eager"` (never `loading="lazy"`), `fetchpriority="high"`, and statically discoverable in initial HTML.
  - Below-fold images: `loading="lazy"` and `decoding="async"`.

---

## Domain 21 *(Added)*: Indexing Controls, Canonicals & Structured Data

### Checks
- **No Unintended `noindex`:** Inspect both `<meta name="robots" content="...">` and HTTP `X-Robots-Tag` headers on every production route (`P0` Blocker if homepage/key landing pages send `noindex`). Verify preview/staging deployments *do* send `X-Robots-Tag: noindex` or require auth.
- **Canonical URLs:** Every indexable page sets `<link rel="canonical" href="https://...">` matching the preferred host (`www` vs apex) and trailing-slash policy, with `301`/`308` redirects consolidating alternate forms.
- **Multilingual (`hreflang`, if applicable):** Bidirectional `hreflang` links including `x-default` and matching canonical URLs.
- **Structured Data (JSON-LD):** `<script type="application/ld+json">` parses as valid JSON, matches visible page content/author/organization/product facts, and escapes `<` as `\u003c` to prevent script-tag breakout.
