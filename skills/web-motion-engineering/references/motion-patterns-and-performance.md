# Motion Patterns, Timing & Compositor Performance

## 1. When NOT to Animate
- Keyboard typing echo, cursor movement, or high-frequency menu opens (command palettes `Cmd+K`, right-click context menus).
- Dense data-table row hovers (use instant or `<= 100ms` background-color swap).
- Multi-step critical forms where users want speed—never force users to wait for a `600ms` transition before typing.

---

## 2. Compositor-Safe Properties vs. Layout Thrash

| Avoid Animating (Layout / Paint) | Prefer Instead (Compositor) |
| :--- | :--- |
| `width` / `height` | `transform: scale(...)` or `clip-path` (or CSS Grid `grid-template-rows: 0fr -> 1fr` on small disclosures) |
| `top` / `left` / `right` / `bottom` / `margin` | `transform: translate3d(...)` / `translate(...)` |
| Heavy `box-shadow` blur morphing | Animate `opacity` on a pre-rendered pseudo-element shadow layer |

*(Note: `transform` does not trigger layout reflow, so verify transformed tooltips/cards do not clip or overlap adjacent controls.)*

---

## 3. Interruptible Transitions vs. Keyframes
- **Interactive States (Hover, Focus, Open/Close, Tabs):** Use CSS `transition` (or spring physics) so if a user clicks `"Close"` halfway through opening, the animation reverses smoothly from its current position.
- **One-Shot Non-Interactive Sequences:** Reserve `@keyframes` for isolated, non-reversible entrances or deterministic progress indicators.

---

## 4. Practical Duration & Easing Baseline
Match the project's existing motion tokens when present. Otherwise use compact, crisp curves:

| Surface / Action | Duration | Easing Rule |
| :--- | :---: | :--- |
| Button press (`scale(0.97)`), hover tint | `100–150ms` | `ease-out` |
| Popover, tooltip, dropdown enter | `150–200ms` | `cubic-bezier(0.16, 1, 0.3, 1)` (fast start, gentle settle) |
| Popover/modal exit | `120–160ms` | `ease-in` (exits should feel faster than entrances) |
| Drawer / sheet / page-region move | `220–320ms` | `cubic-bezier(0.22, 1, 0.36, 1)` |

---

## 5. View Transitions API & Loading Skeleton Timing
- **View Transitions Progressive Enhancement:**
  ```js
  if (!document.startViewTransition || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    updateDOM();
  } else {
    document.startViewTransition(() => updateDOM());
  }
  ```
  Ensure `view-transition-name` is unique per visible element at capture time—duplicate names abort the transition.
- **Skeleton Delay Rule:** Delay showing a loading skeleton by `250–300ms` (`animation-delay` or timer); once visible, keep it steady long enough to avoid jarring 50ms flashes.
