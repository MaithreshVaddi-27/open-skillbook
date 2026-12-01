# Media Processing, SVG XSS & Isolated Blob Delivery

## 1. SVG, XML, PDF & Office Parsing Hazards

Raster images (`PNG`, `JPEG`, `WebP`) and active document formats fail in fundamentally different ways:

| Format | Primary Risk | Required Hardening |
| :--- | :--- | :--- |
| **SVG** | Full XML + HTML DOM execution (`<script>`, `onload=`, `<foreignObject>`, external `<use href>`) -> **Stored XSS** | Prefer banning SVG for user avatars/attachments. If required: sanitize with strict SVG allowlist (remove `<script>`, `on*`, `foreignObject`, `javascript:`/`data:` URLs), **or** rasterize via headless sandbox, **and** never serve inline on main app origin. |
| **PNG / JPEG / WebP** | Pixel-flood DoS (`100000x100000` tiny file), polyglot trailing bytes, EXIF GPS/device PII leak | Set library max pixel threshold (e.g., Pillow `Image.MAX_IMAGE_PIXELS`), verify dimensions from header *before* decoding pixels, re-encode cleanly to strip EXIF/XMP/ICC secrets and polyglot payloads. |
| **PDF** | Embedded JavaScript, `/Launch` actions, form-submit SSRF, huge xref tables | Parse in isolated worker/container with tight CPU + RAM + timeout limits; serve with `Content-Disposition: attachment` or render safely via sandboxed viewer origin. |
| **CSV / XLSX** | Spreadsheet formula injection (`=`, `+`, `-`, `@` cells) + XLSX XXE XML bombs | Neutralize formula prefixes before export (`'` or RFC-safe quoting); configure XML parsers (`defusedxml` / `disallow-doctype-decl`) against XXE and billion-laughs entity expansion. |

---

## 2. Safe Blob Delivery Architecture

1. **Origin Isolation (Highest Protection):** Serve untrusted user content from a dedicated cookieless domain (e.g., `files-usercontent.example.net`, separate from `app.example.com`) so even if a parser bug renders active HTML/JS, it has zero access to session cookies, `localStorage`, or same-origin APIs.
2. **Mandatory Response Headers on Every User File Download:**
   - `X-Content-Type-Options: nosniff` — stops browsers from MIME-sniffing an innocent `.txt` or `.bin` into `text/html`.
   - `Content-Disposition: attachment; filename="safe.pdf"; filename*=UTF-8''...` — forces download instead of inline script execution for documents/HTML/SVG. Strip `\r`, `\n`, `"`, `;`, and path separators from the header filename.
   - `Content-Security-Policy: default-src 'none'; sandbox` — blocks scripts, plugins, and forms even if a file somehow renders inline.
   - `Cache-Control: private, no-store` for tenant-private signed downloads (prevent shared proxy caching of confidential files).
3. **Never Redirect Unauthenticated Private Files:** Verify tenant authorization *before* generating short-lived (`<= 60s–300s`) signed GET URLs or streaming blobs through an authorized proxy.
