# Intrinsic CSS, Container Queries & WCAG 1.4.10 / 1.4.12

## 1. Intrinsic Grids & Flex Overflow Defenses

### Auto-Responsive Grid Without Media Queries
```css
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
  gap: 1.5rem;
}
```
`min(100%, 18rem)` prevents narrow screens (`< 288px` inner width) from overflowing.

### Top 5 Causes of Horizontal Overflow & Fixes
| Cause | Fix |
| :--- | :--- |
| `width: 100vw` on page sections | Use `width: 100%` (`100vw` includes classic scrollbar width and overflows). |
| Flex/Grid child with long text/URL/`<pre>` | Add `min-width: 0` on the flex/grid item + `overflow-wrap: anywhere`. |
| Header/nav/tab bar with `flex-wrap: nowrap` | Use `flex-wrap: wrap` (or intentional horizontal scroll container with `max-width: 100%`). |
| Edge-pinned absolute badge (`left: 100%; transform: translateX(-50%)`) | Anchor inward (`inset-inline-end: 0; transform: none;`). |
| Media (`<img>`, `<video>`, `<iframe>`, `<svg>`) wider than parent | Apply `max-width: 100%; height: auto;` (preserving explicit HTML aspect ratio). |

---

## 2. CSS Container Queries (Baseline Supported)
Use `container-type: inline-size` (avoid full `size` unless fixed height is deliberate) so reusable cards/widgets adapt to sidebar vs. main-column placement:

```css
.widget-host {
  container-type: inline-size;
  container-name: widget;
}

@container widget (min-width: 30rem) {
  .widget-body {
    display: grid;
    grid-template-columns: 1fr auto;
    align-items: center;
  }
}
```

---

## 3. Mobile Viewport Units & Safe Areas
- **Avoid `100vh` for full-height drawers/heroes:** Dynamic mobile browser bars clip or jump. Use `100dvh` (dynamic) for interactive overlays and `100svh` (small/stable) for initial above-fold hero framing, with `100vh` fallback if targeting legacy embedded webviews.
- **Notch / Home-Indicator Safe Areas:** Pad fixed/sticky edge bars with `env(safe-area-inset-bottom)` / `env(safe-area-inset-inline-start)` when `viewport-fit=cover` is used.

---

## 4. WCAG 2.2 `1.4.10` Reflow & `1.4.12` Text Spacing
- **Reflow (`1.4.10`, AA):** Single-direction scrolling at `320px` CSS width (and `400%` zoom at `1280px`). Only genuinely 2D content (data tables, maps, diagrams, wide toolbars) is excepted—and must scroll inside its own container, not the whole document.
- **Text Spacing (`1.4.12`, AA):** Layouts must remain intact without clipped or overlapping text when users apply:
  - `line-height: 1.5`
  - `margin-bottom` after paragraphs `>= 2 * font-size`
  - `letter-spacing: 0.12em`
  - `word-spacing: 0.16em`
- **Rule:** Use `min-height` instead of `height` on buttons, cards, nav items, and banners.
