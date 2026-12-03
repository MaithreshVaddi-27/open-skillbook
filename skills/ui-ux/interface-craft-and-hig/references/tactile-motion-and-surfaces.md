# Tactile Physics, Velocity Handoff & Surface Craft

## 1. Interruptible Gesture & Spring Mechanics

When elements respond to touch or pointer input, fixed-duration `@keyframes` break down the moment a user reverses course mid-flight. Use springs driven by presentation position and velocity:

| Interaction Type | Spring Config | Behavior |
| :--- | :--- | :--- |
| **Reposition, modal/drawer open-close, hover settle** | Critically damped (`damping: 1.0`, `bounce: 0`, `response: 0.35s`) | Smooth settle with zero distracting bounce |
| **Momentum release / card flick / pull-to-refresh snap** | Lightly underdamped (`damping: 0.8`, `bounce: 0.2`, `response: 0.35s`) | Carries release velocity naturally without rubber-band wobble |
| **Pointer press / tactile button feedback** | Instant `:active` `scale(0.97)` (`90–120ms ease-out`) | Immediate acknowledgment on press down; revert cleanly on cancel |

- **Velocity handoff rule:** Record timestamped `(pos, t)` samples across the final ~50–80ms of `pointermove` (resetting when a finger pauses >100ms before lift) and pass `(distanceRemaining ? velocity : 0)` as initial spring velocity.
- **2D independence:** Run separate springs for `x` and `y` so diagonal flicks don't distort along one axis when one direction hits a boundary.

## 2. Concentric Radii, Optical Alignment & Shadows

- **Nested Corner Rule:** `outerRadius = innerRadius + innerPadding`. Mismatched concentric radii make cards look subtly broken; if inner radius is `8px` inside `12px` padding, outer radius is `20px` (or `0px` square).
- **Optical Play / Chevron Alignment:** Geometrically centering a triangle (`Play` icon) inside a circle looks shifted left due to visual weight; shift play glyphs `+1px`–`+2px` right optically (`translate-x-[1px]`).
- **Tinted, Subtle Elevation:** Tint shadow RGBA hues subtly toward background tone (`rgba(15, 23, 42, 0.08)` instead of muddy pure black) and pair crisp `1px` structural hairlines (`rgba(..., 0.08)`–`0.12`) with subtle top inner highlights on elevated cards/glass.

## 3. Liquid Glass & Translucent Materials

Translucent layers (CSS `backdrop-filter: blur(...)` or SwiftUI `.glassEffect`) rely on underlying content contrast:
- Never place low-opacity secondary text directly over unblurred busy photography.
- Provide an explicit `@media (prefers-reduced-transparency: reduce)` rule upgrading translucent layers to solid semantic surface tokens.
- On scrolling overlays, never apply CSS `filter: blur()` or grain SVGs inside high-frequency scroll containers—pin fixed decorative pseudo-elements only and set `pointer-events: none`.
