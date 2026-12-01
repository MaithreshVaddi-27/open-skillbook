# Fluid Typography, Spacing, Radii & Elevation Tokens

## 1. Typography Token System

- **Fewer Roles, Clear Hierarchy:** Define semantic text roles (`display`, `h1`, `h2`, `h3`, `body`, `body-sm`, `label`, `code`) instead of 15 arbitrary pixel sizes.
- **Fluid Scaling Without Breakpoint Thrash:** Combine `rem` + `vi`/`vw` inside `clamp()` (never `vw` alone, which prevents users from zooming text — `WCAG 1.4.4`):
  ```css
  :root {
    --text-display: clamp(2.0rem, 1.5rem + 2.2vi, 3.25rem);
    --text-h1: clamp(1.75rem, 1.4rem + 1.4vi, 2.5rem);
    --text-h2: clamp(1.375rem, 1.2rem + 0.8vi, 1.875rem);
    --text-body: 1rem;       /* Keep mobile form inputs >= 16px to prevent iOS Safari auto-zoom */
    --text-caption: 0.875rem;
  }
  ```
- **Unitless Line-Height & Measure Tokens:**
  - `--leading-tight: 1.15` (display/H1)
  - `--leading-snug: 1.3` (H2/H3/cards)
  - `--leading-normal: 1.55` (body prose)
  - `--measure-prose: 65ch` (keeps long-form reading lines between 45 and 75 characters).
- **Legibility Guardrails:**
  - Body text (`< 18px`): weight `400` or heavier (`100`–`300` reserved for display `>= 28px` with verified contrast).
  - Numeric/tabular data (tables, prices, timers, KPI deltas): `font-variant-numeric: tabular-nums`.
  - Use standard CSS properties (`font-weight`, `font-variant-numeric: tabular-nums`) over raw OpenType `font-variation-settings` / `font-feature-settings` so fallbacks still behave cleanly.

---

## 2. Spacing, Radii & Elevation Discipline

- **Compact Spacing Scale (4px base):**
  `--space-1: 0.25rem` (4px), `--space-2: 0.5rem` (8px), `--space-3: 0.75rem` (12px), `--space-4: 1rem` (16px), `--space-6: 1.5rem` (24px), `--space-8: 2rem` (32px), `--space-12: 3rem` (48px).
  - **Proximity rule:** Keep gap *between* separate groups at least `2×` the gap *inside* a group (e.g., `8px` label-to-input, `16px+` field-to-field).
- **One Radius Personality:** Pick sharp (`2–4px`), soft (`8–12px`), or pill-accented and apply consistently across controls.
- **Nested Radius Invariant:** Prevent corner pinching by computing inner radius from outer radius minus padding:
  `--radius-inner: max(0px, calc(var(--radius-outer) - var(--container-padding)));`
- **Elevation Hierarchy (Light vs. Dark):**
  - Light mode: subtle downward shadow + hairline border (`1px solid var(--color-border-subtle)`).
  - Dark mode: shadows dissolve on dark backgrounds—communicate elevation by **stepping surface lightness upward** (`bg-canvas` -> `bg-surface` -> `bg-overlay`) plus crisp `1px` top/outer hairline borders.
- **Z-Index Scale:** Define explicit named layers (`--z-base: 0`, `--z-sticky: 20`, `--z-overlay: 40`, `--z-modal: 50`, `--z-toast: 60`)—never arbitrary `z-index: 99999`.
