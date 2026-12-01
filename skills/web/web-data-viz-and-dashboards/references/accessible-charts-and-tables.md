# Accessible Web Charts, Responsive Tables & Dashboard States

## 1. Accessible Chart Pattern (SVG / Canvas + Semantic Table Fallback)

Screen readers cannot reliably navigate complex SVG paths or `<canvas>` pixels. Use one of two verified patterns (see starter templates in `assets/accessible-bar-chart.html` and `assets/responsive-data-table.html`):
1. **Chart + Accessible Table (`<details>` or Visible Toggle):** Mark the decorative/visual chart wrapper `aria-hidden="true"` inside a labeled `role="region"` (`aria-labelledby`) and provide a clean HTML `<table>` with `<caption>` and `<th scope="col|row">` so keyboard and screen-reader users get 100% data parity.
2. **Interactive Keyboard Series (when clickable drill-downs exist):** Give interactive bars/points native `<button>` overlays or `tabindex="0"` + `role="button"`, clear `aria-label` (e.g., `"East region: $15,000"`), visible `:focus-visible` outlines, and keyboard-triggered tooltips (`onFocus`/`onBlur` + `Esc` to dismiss).

### Tooltip & Touch Rules
- Never restrict data values to `:hover` only—desktop keyboard users and mobile touch users cannot hover. Support click/tap focus OR place direct data labels on small datasets.
- Keep tooltips bounded inside the chart/viewport (`scrollWidth === clientWidth`).

---

## 2. Dense & Responsive Data Tables

- **Semantic Markup:** Always use `<table>`, `<caption>`, `<thead>`, `<tbody>`, `<th scope="col">`, and `<th scope="row">`.
- **Numeric Alignment:** Right-align numbers (`text-align: end`) and apply `font-variant-numeric: tabular-nums` so decimal points and digits stack vertically without jitter.
- **Sticky Headers Without Focus Occlusion (`WCAG 2.4.11`):** Keep sticky `<thead>` z-index layered cleanly and verify `scroll-padding-top` keeps focused row links/buttons visible beneath sticky headers.
- **Mobile Overflow Handling:**
  - Option A (Wide financial/comparison tables): Wrap `<table>` in a dedicated horizontal scroll container (`overflow-x: auto; max-width: 100%;`) with `tabindex="0"` + `role="region"` + `aria-labelledby` (keyboard scrollable)—**never** let the entire document scroll horizontally.
  - Option B (Simple 3–4 column lists): Reflow rows into stacked key-value cards below mobile breakpoint while preserving label-value association.

---

## 3. Dashboard & Chart Edge States

| State | Required UI Behavior |
| :--- | :--- |
| **Loading** | Match chart/KPI card height in skeleton state to prevent CLS jump; delay spinner/skeleton ~250–300ms on fast refreshes. |
| **Empty (`0` rows)** | Explain why empty (`"No transactions in the selected 7-day range"`) + offer action (`"Reset date filter"`). Never draw an empty broken axis. |
| **Zero (`0` value)** | Display `"0"` explicitly (`$0.00`, `0 errors`); never replace real zeros with `"-"` or blank space. |
| **Sparse (`1–2` points)** | Render discrete markers/bars cleanly instead of a broken spline or misleading extrapolation. |
| **Partial Failure** | Isolate failed cards with inline retry (`"Couldn't load latency chart — Try again"`) so healthy KPI cards remain usable. |
| **Streaming / Live Updates** | Throttle rapid live-chart updates, provide a Pause/Freeze control (`WCAG 2.2.2`), and avoid overwhelming `aria-live` regions on every tick. |
| **Reduced Motion** | Disable animated chart entry sweeps and pulsing skeletons under `@media (prefers-reduced-motion: reduce)`. |
