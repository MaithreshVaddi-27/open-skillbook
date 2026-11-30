# Web Motion & Micro-Interaction Audit Template

Use this structure when reporting motion performance, View Transitions, and reduced-motion findings.

```markdown
# Web Motion Engineering Report

- **Target:** `<CSS, components, or motion configs>`
- **Mode:** `Audit (Read-Only) | Optimize | Implement`
- **Motion Stack:** `<CSS | WAAPI | View Transitions API | Motion Library>`

---

## Findings by Severity

| Severity | Location (`file:line`) | Category | Observed Issue | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `<path:line>` | `<Layout Thrash | Reduced Motion | Blocking Latency | WCAG 2.2.2/2.3.1 | Keyframe Reversal>` | `<snippet>` | `<compositor-safe / reduced-motion fix>` |

---

## Accessibility & Performance Summary
- **Compositor-Only Properties (`transform`/`opacity`):** `PASS | FAIL`
- **`@media (prefers-reduced-motion: reduce)` Coverage:** `PASS | FAIL | PARTIAL`
- **No Motion-Only State Cues (`aria-expanded`/`aria-busy`/static cue):** `PASS | FAIL`
- **Runtime Frame Pacing / INP Impact:** `PASS | FAIL | UNVERIFIED (No Browser Trace)`
```
