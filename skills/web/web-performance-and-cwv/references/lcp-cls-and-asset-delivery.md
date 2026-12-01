# LCP, CLS & Static Asset Delivery Rules

## 1. Critical Rendering Path & Hero Media (LCP <= 2.5s)

1. **Discoverability First:** The LCP `<img>` must appear directly in initial server HTML (not injected solely by client JS after bundle hydration).
2. **Prioritize Without Hurting Siblings:** Mark ONLY the single LCP hero image with `fetchpriority="high"` and `loading="eager"` (or omit `loading="lazy"`). Adding `fetchpriority="high"` to 12 gallery cards cancels its benefit.
3. **Serve Responsive Modern Formats:** Provide `AVIF`/`WebP` `<source>` or responsive `srcset`/`sizes` so a `375px` mobile screen does not download a `2400px` desktop banner.
4. **Eliminate CSS/Font Critical-Path Stall:** Self-host subsetted `.woff2` fonts on the same origin (eliminating extra DNS/TLS handshakes), preload only primary display/body weights used above the fold, and keep `font-display: swap` paired with matched metric overrides to minimize jump.

---

## 2. Layout Stability & Caching Matrix (CLS <= 0.1)

| Asset / Surface | Layout Shift Cause | Fix |
| :--- | :--- | :--- |
| **`<img>` / `<video>` / `<iframe>`** | Browser calculates `0x0` box before header arrives | Always set `width` + `height` attributes (CSS `max-width: 100%; height: auto;` preserves responsiveness cleanly). |
| **Dynamic Cookie/Promo Banners** | Pushes page body down `60px` after mount | Overlay/dock at viewport edge (`position: fixed`) OR reserve fixed container height on initial render. |
| **Async Tables / Charts** | Empty `0px` placeholder suddenly expands to `360px` | Set `min-height` / explicit skeleton container dimensions matching resolved layout (`web-data-viz-and-dashboards`). |
| **Static Build vs HTML Cache** | Browsers cache stale `index.html` pointing to deleted hashed JS chunks (`404`) | Serve `HTML`: `Cache-Control: public, max-age=0, must-revalidate`; hashed JS/CSS/assets: `public, max-age=31536000, immutable`. |
