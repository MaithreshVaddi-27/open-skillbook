# Reduced Motion & Accessibility Compliance

## 1. `prefers-reduced-motion` Implementation

Reduced motion does **not** always mean "zero transition"—it means **zero vestibular-triggering spatial motion** (no sliding, zooming, spinning, or parallax):

```css
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }

  ::view-transition-old(*),
  ::view-transition-new(*) {
    animation: none !important;
  }
}
```
- **Nuanced Alternative:** For essential loading spinners or opacity state fades, replace spatial `translate`/`scale` transforms with a subtle `opacity` fade (`<= 150ms`) inside `@media (prefers-reduced-motion: reduce)` rather than leaving static elements appearing frozen.
- **JS Libraries:** Check `window.matchMedia('(prefers-reduced-motion: reduce)').matches` before initializing JS spring/scroll animations, and wrap Framer Motion trees with `<MotionConfig reducedMotion="user">` when that library is used.

---

## 2. WCAG 2.2 Motion & Temporal Criteria

| Criterion | Level | Requirement | How to Comply |
| :--- | :---: | :--- | :--- |
| **2.2.2 Pause, Stop, Hide** | A | Auto-playing moving, blinking, scrolling, or auto-updating content lasting `> 5s` must offer a user control to pause, stop, or hide it. | Add a keyboard-accessible Pause/Play button on carousels, marquees, or live-updating feeds—or avoid auto-advancing altogether. |
| **2.3.1 Three Flashes** | A | Nothing may flash more than `3` times in any 1-second period above flash/red thresholds. | Ban strobing loaders, rapid high-contrast color flickers, and sudden bright flashes. |
| **2.3.3 Animation from Interactions** | AAA | Non-essential motion triggered by user interaction (scroll parallax, hover zoom, card flips) can be disabled. | Honor `prefers-reduced-motion: reduce` everywhere; avoid scroll-jacking. |

---

## 3. Focus, Keyboard & Pointer Safety During Motion
- Never hide or delay focus arrival behind a long animation; `:focus-visible` outlines must appear immediately when tabbing.
- Do not animate elements off-screen while keeping them keyboard-focusable—apply `inert` or `hidden` / `display: none` when collapsed/closed.
- Provide a single-pointer click/keyboard alternative for any swipe or drag-to-dismiss gesture (`WCAG 2.5.7 Dragging Movements`).
