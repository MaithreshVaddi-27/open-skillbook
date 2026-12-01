# UX Laws Audit & Remediation Report Template

Use this structure in `audit` mode (or as the verification summary after `improve`/`implement`). Never claim runtime UX or WCAG conformance from static code inspection alone.

---

```markdown
# UX Laws & Interface Engineering Report

- **Target:** `<file paths, components, and/or URL>`
- **Mode:** `Audit (Read-Only) | Improve | Implement`
- **Stack & Design System:** `<detected framework, CSS system, existing tokens preserved>`
- **Primary User Task & Context:** `<inferred or confirmed task, audience, and risk level>`
- **Verification Surface:** `<Static Code Only | Browser Rendered (viewports tested) | Untested Surfaces>`

---

## Prioritized Findings (Highest Impact First)

### P0 — Critical Usability / Accessibility Blockers
- **[Law / Criterion — Short Title]** (`Confirmed Runtime Fact` | `Confirmed Code Defect` | `Static Hypothesis`)
  - **Location:** `<file:line or DOM selector>`
  - **Principle Violated:** `<e.g., Fitts's Law + WCAG 2.2 AA 2.5.8 / Feedback Loops>`
  - **User Impact:** `<Exact breakdown in task completion, comprehension, or accessibility>`
  - **Minimal Fix:** `<Concrete change preserving existing design system>`

### P1 — High-Friction UX Defects
- ...

### P2 — Medium Clarity & Polish / P3 — Advisory
- ...

---

## Law & Engineering Coverage Summary

| Area | Laws / Criteria Evaluated | Status | Notes / Tradeoffs |
| :--- | :--- | :---: | :--- |
| **Cognitive & IA** | Hick, Miller, Jakob, Recognition>Recall, Progressive Disclosure, Tesler, Occam, Pareto/Zeigarnik | PASS / FAIL / PARTIAL / UNVERIFIED | ... |
| **Perceptual & Gestalt** | Aesthetic-Usability, Visual Hierarchy, Proximity, Similarity, Common Region, Von Restorff, Serial Position, Figure-Ground/Prägnanz | ... | ... |
| **Interaction & Ergonomics** | Fitts, Doherty (<=400ms), Feedback Loops (4 states), Postel, Peak-End, Goal-Gradient, Error Prevention/Undo | ... | ... |
| **WCAG 2.2 AA & Responsive** | Contrast, Reflow (`scrollWidth==0`), Keyboard/Focus (`2.4.11`), Target Size (`2.5.8`), Reduced Motion | ... | ... |

---

## Tradeoffs & Deliberate Non-Changes
- `<Document laws intentionally NOT applied (e.g., kept 10 scannable directory links instead of hiding behind sub-menus; preserved brand typography/tokens rather than rewriting UI).>`

---

## Verification & Unverified Limits
- **Verified Checks:** `<exact tests, build, scrollWidth, keyboard/focus, or lint checks executed>`
- **Unverified / Manual Checks Needed:** `<e.g., computed contrast over background images, mobile 375px scrollWidth, real-user task timing if no browser ran>`
```
