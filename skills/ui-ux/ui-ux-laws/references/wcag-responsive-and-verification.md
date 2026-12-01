# WCAG 2.2 AA, Responsive Integrity & Cross-Agent Verification

Use this guide as the normative engineering gate whenever auditing or shipping UI changes. Distinguish verified runtime measurements from static code hypotheses.

---

## 1. WCAG 2.2 Level AA Verification Matrix

| Criterion | Level | Normative Requirement | Engineering Check & Fix |
| :--- | :---: | :--- | :--- |
| **1.4.3 Contrast (Min.)** | AA | `>= 4.5:1` normal text; `>= 3:1` large text (`>=18pt/24px` regular or `>=14pt/18.67px` bold) | Check foreground vs. effective background (including images/gradients/overlays). |
| **1.4.11 Non-text Contrast** | AA | `>= 3:1` for UI component borders/states (inputs, switches, focus rings) and meaningful graphics | Ensure input borders, checkboxes, and custom controls don't fade into background. |
| **1.4.1 Use of Color** | A | Color is never the *only* visual means of conveying info, errors, or links | Pair error red with icon + text; underline inline prose links or provide clear non-color signifier. |
| **1.4.10 Reflow** | AA | No horizontal scrolling at `320px` CSS width (vertical content) and up to `200%`/`400%` zoom | Run the Narrow Overflow Gate below; avoid `100vw`, fixed pixel widths, and `flex-wrap: nowrap` rows. |
| **2.1.1 / 2.4.7 Keyboard & Focus** | A/AA | All functionality operable by keyboard (`Tab`, `Enter`, `Space`, `Esc`); visible focus indicator | Never strip `outline: none` without a clear `:focus-visible` ring; no `tabindex > 0`; trap focus inside open modals and restore on close. |
| **2.4.11 Focus Not Obscured (Min.)** | AA | Focused element is never completely hidden by sticky headers, footers, or floating banners | Add `scroll-margin-top` / `scroll-padding-top` matching sticky header height; keep floating widgets clear of focused controls. *(Note: `2.4.13` Focus Appearance `>=2px` + `3:1` is Level AAA—recommended best practice, not AA failure.)* |
| **2.5.8 Target Size (Min.)** | AA | Interactive targets `>= 24×24` CSS px (or 24px spacing circle clears neighbors; inline prose links excepted) | Add padding/min-size on icon buttons, pagination, close icons; aim for `44×44` px on touch targets. |
| **3.3.1–3.3.4 / 3.3.7 Forms** | A/AA | Labels associated (`<label for>`), clear error suggestions, confirmation/reversibility for legal/financial/data mutations, no redundant re-entry | Bind errors with `aria-describedby` + `aria-invalid="true"`; auto-fill repeated step fields. |
| **4.1.2 / 4.1.3 Name, Role, Value & Status** | A/AA | Semantic HTML (`<button>`, `<a href>`, `<main>`, `<nav>`), `aria-label` on icon-only controls, `aria-live` on dynamic status | Replace clickable `<div>`/`<span>` with native `<button>`; announce toasts/validation summaries via `role="status"` / `role="alert"`. |
| **Reduced Motion (`2.3.3` / UX)** | Best/AAA | Respect `@media (prefers-reduced-motion: reduce)` | Disable/simplify parallax, auto-scroll, and large spatial transitions when reduced motion is enabled. |

---

## 2. Mandatory Narrow-Width Overflow Gate

Horizontal overflow frequently hides at desktop (`1440px`) and breaks at tablet (`768–1024px`) or mobile (`375px` / `320px`).

### Browser Check (When Playwright / DevTools Available)
Test at `375px` and `768px` (plus `1440px`):
```js
document.documentElement.scrollWidth - document.documentElement.clientWidth === 0
```
If `> 0`, inspect offending elements:
```js
[...document.querySelectorAll('*')].filter(el => {
  const r = el.getBoundingClientRect();
  return r.right > window.innerWidth + 1 || r.left < -1;
}).map(el => ({ tag: el.tagName, cls: el.className, right: Math.round(el.getBoundingClientRect().right) }));
```

### Static Defenses (Apply in Code)
- Use `flex-wrap: wrap` on growing header/nav/filter rows instead of `nowrap`.
- Add `min-width: 0` on flex/grid children containing long titles, URLs, or `<pre>` blocks.
- Replace `width: 100vw` with `width: 100%` (avoids ~15px classic scrollbar overflow).
- Apply `overflow-wrap: anywhere` on user-generated URLs, hashes, and long unbroken text.
- Use `overflow-x: clip` (not `hidden`) if needed as a last-resort safety net so `position: sticky` continues working—**after** fixing the overflowing element.

---

## 3. Cross-Agent Verification Routing & Fallbacks

| Capability Available | How to Verify | How to Report |
| :--- | :--- | :--- |
| **Playwright / Browser DevTools / Lighthouse** | Render at `375px`, `768px`, `1440px`; check `scrollWidth`, run accessibility/contrast audit, `Tab` through interactive controls, exercise loading/error/form states. | Report observed pass/fail with viewport, selector, and measured values (`Confirmed Fact`). |
| **Static Code Only (No Browser / Headless Env)** | Inspect HTML/JSX/templates, CSS layout rules, token contrast pairs, semantic tags, `:focus-visible`, ARIA attributes, and state branches. | Report code-level findings (`Static Hypothesis` or `Confirmed Code Defect`), and explicitly mark rendered layout, computed contrast, focus occlusion, and timing checks as `UNVERIFIED (No Browser)`. |
