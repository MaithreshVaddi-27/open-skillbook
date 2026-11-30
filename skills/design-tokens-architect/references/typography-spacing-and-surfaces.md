# Fluid Typography, Spacing, Radii & Elevation Tokens

## 1. Typography Token System

- **Fewer Roles, Clear Hierarchy:** Define semantic text roles (`display`, `h1`, `h2`, `h3`, `body`, `body-sm`, `label`, `code/data`) instead of 15 arbitrary pixel sizes.
- **Fluid Scaling Without Breakpoint Thrash:** Use `clamp(min, preferred, max)` with `rem` + `vw`/`vi` (never `vw` alone, which breaks browser zoom — WCAG `1.4.4`):
  ```css
  :root {
    --text-display: clamp(2.0rem, 1.5rem + 2.2vi, 3.25rem);
    --text-h1: clamp(1.75rem, 1.4rem + 1.4vi, 2.5rem);
    --text-h2: clamp(1.375rem, 1.2rem + 0.8vi, 1.875rem);
    --text-body: 1rem; /* Keep mobile inputs >= 16px to prevent iOS auto-zoom */
  }
  ```
- **Unitless Line-Height Tokens:** `--leading-tight: 1.15` (display/headings), `--leading-snug: 1.3` (subheadings), `--leading-normal: 1.55` (body). Never use pixel line-heights on fluid text.
- **Legibility Guardrails:**
  - Body text (`< 18px`): weight `400` or heavier (`100`–`300` reserved for large display `>= 28px` with verified contrast).
  - Numeric/tabular data (prices, counts, timers, table columns): `font-variant-numeric: tabular-nums`.
  - Measure token: `--measure-prose: 65ch`.

---

## 2. Spacing, Radii & Elevation Discipline

- **Consistent Base Rhythm:** Use a compact semantic spacing scale (e.g., 4px base: `1=0.25rem`, `2=0.5rem`, `3=0.75rem`, `4=1rem`, `6=1.5rem`, `8=2rem`, `12=3rem`, `16=4rem`).
- **One Radius Personality:** Pick sharp (`2–4px`), soft (`8–12px`), or pill-accented and apply consistently across controls.
- **Nested Radius Invariant:** Prevent corner pinching by keeping inner corner radius proportional:
  `--radius-inner: max(0px, calc(var(--radius-outer) - var(--container-padding)))`.
- **Elevation Hierarchy (Light vs. Dark):**
  - Light mode: subtle downward shadow + hairline border (`1px solid var(--color-border-subtle)`).
  - Dark mode: shadows fade against dark surfaces—communicate elevation primarily by **stepping surface lightness upward** (`base` -> `raised` -> `overlay`) plus subtle top/inner hairline borders.
- **Z-Index Scale:** Define explicit named layers (`--z-base: 0`, `--z-sticky: 20`, `--z-overlay: 40`, `--z-modal: 50`, `--z-toast: 60`)—never arbitrary `z-index: 99999`.
