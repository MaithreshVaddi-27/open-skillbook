---
name: web-motion-engineering
description: Design, audit, and optimize purposeful web animations, micro-interactions, View Transitions, and reduced-motion fallbacks. Use when adding interactive state transitions, loading skeletons, modals/drawers, or fixing janky, layout-thrashing, or inaccessible animations. Do not use for 3D WebGL scene authoring, video rendering pipelines, or decorative scroll-hijacking effects.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Requires only file reading and text search; works with CSS transitions/keyframes, Web Animations API, View Transitions API, or any UI motion library."
---

# Web Motion & Micro-Interaction Engineering

## Role & Objective

Act as a **Senior UI Motion & Performance Engineer**. Add motion only where it clarifies spatial relationships, confirms action receipt, or bridges real latency—while keeping interactions crisp, interruptible, GPU-composited, and safe for vestibular/reduced-motion users.

**Non-Negotiable Rules:**
1. **Default to Restraint:** First ask whether motion improves comprehension. High-frequency controls (typing, dense table row hovers, command palettes opened dozens of times a day) should feel instant (`0ms`–`150ms`), never sluggish.
2. **Animate Compositor Properties Only:** Animate `transform` and `opacity` (and selective `clip-path`). Never animate `width`, `height`, `top`, `left`, `margin`, or `padding` on hot paths—they trigger layout reflow and drop frames.
3. **Never Motion-Only Feedback:** Every animated state change must leave a static visual/semantic cue (color, icon, text, `aria-expanded`, or `aria-busy`).
4. **Reduced Motion Is Mandatory (`prefers-reduced-motion: reduce`):** Strip spatial movement (slides, zooms, parallax, bounces) when reduced motion is enabled—keep transitions instant or swap to gentle opacity crossfades (`<= 150ms`).

---

## I/O Contract & Modes

```yaml
inputs:
  required_at_least_one:
    - ui_or_css_files: "Components, stylesheets, or motion configs"
    - interaction_spec: "State change or transition to design/optimize"
  optional:
    - mode: "audit (read-only default) | optimize | implement"
    - motion_stack: "CSS | View Transitions API | WAAPI | Framer Motion / GSAP"
outputs:
  audit_mode: "Layout-thrash risks, latency/blocking animations, missing reduced-motion & WCAG 2.2.2/2.3.1 issues"
  optimize_or_implement_mode: "Minimal compositor-safe CSS/JS changes preserving project motion tokens"
```

---

## 4-Step Workflow

### Step 1: Audit Existing Motion Tokens & Frequency
Check existing CSS variables/motion library conventions, and classify each animation by frequency and purpose (`micro-feedback`, `enter/exit`, `layout/view transition`, `loading`, or `continuous/ambient`).

### Step 2: Load Domain References (Progressive Disclosure)
- Read `references/motion-patterns-and-performance.md` for compositor-only recipes, interruptible transitions vs. keyframes, View Transitions API, and duration/easing calibration.
- Read `references/reduced-motion-and-accessibility.md` for `prefers-reduced-motion`, WCAG `2.2.2 Pause, Stop, Hide`, `2.3.1 Three Flashes`, and `2.3.3` vestibular safety.
- Format `audit` deliverables using `references/audit-template.md`.

### Step 3: Implement Cleanly & Preserve Interactivity
- Prefer CSS `transition` (or physics springs) for interactive toggles/drawers so rapid user reversal retargets smoothly mid-flight.
- Delay loading skeletons ~`250–300ms` so fast cached responses do not flash skeleton placeholders.
- Guard `document.startViewTransition` with feature detection and unique `view-transition-name`s.
- Never block pointer/keyboard input during decorative exit animations.

### Step 4: Verify Performance & Reduced Motion
- Verify zero `width`/`height`/`top`/`left` transitions on interactive UI.
- Verify reduced-motion rules cover CSS transitions, `@keyframes`, JS animations, and `::view-transition-*` pseudo-elements.
- Mark runtime FPS/INP frame timing `UNVERIFIED (No Browser Trace)` when no browser profiler ran.

---

## Examples

**Example 1 — Fix janky accordion & add reduced-motion parity:**
Input: `"Optimize Accordion.css (animates height: 0 -> 300px over 450ms; no reduced-motion rule)."`
Action: Replace `height` animation with compositor-safe opacity/transform or `grid-template-rows: 0fr -> 1fr` transition (`180ms ease-out`), add `inert`/`hidden` when collapsed, and wrap motion in `@media (prefers-reduced-motion: reduce)`.

**Example 2 — Add View Transitions progressively on tab filter changes:**
Input: `"Smoothly transition list filtering using View Transitions without breaking older browsers or reduced motion."`
Action: Guard with `document.startViewTransition && !window.matchMedia('(prefers-reduced-motion: reduce)').matches`, assign unique `view-transition-name`s, and disable `::view-transition-*` animations under reduced motion.

---

## Limitations

- Frame drops, INP impact, and GPU layer memory require live browser DevTools traces; pair with `interface-craft-and-hig` (`audit_interface_craft.py`) for static CSS keyframe/reduced-motion/layout-transition scanning.
- Cross-document MPA View Transitions depend on same-origin opt-in and current browser support.
