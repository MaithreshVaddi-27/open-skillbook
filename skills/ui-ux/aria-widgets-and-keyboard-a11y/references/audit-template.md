# ARIA Widgets & Keyboard Accessibility Audit Template

```markdown
# ARIA Widgets & Keyboard A11y Audit Report

- **Target:** `<components, overlays, composite widgets, CSS focus styles>`
- **Standard:** `WCAG 2.2 AA + WAI-ARIA APG`
- **Verification Tool:** `<scripts/audit_aria_widgets.py | Keyboard Walkthrough | Screen Reader Test>`

---

## Widget & Focus Findings (`P0` / `P1`)

| Severity | Location (`file:line`) | Widget / Rule | Observed Defect | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Div Click / Modal Focus / Positive tabIndex / Live Region / Outline>` | `<exact evidence>` | `<deterministic fix>` |

---

## Interactive Accessibility Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Native HTML Semantics (`<button>`, `<a>`, `<dialog>`) | `<status>` | `<zero non-keyboard div clicks>` |
| Natural Focus Order (`no tabIndex > 0`, `:focus-visible`) | `<status>` | `<focus ring contrast + order>` |
| Overlay Focus Trap, `inert`, `Escape` & Return Focus | `<status>` | `<dialog/drawer lifecycle>` |
| Composite Arrow-Key & Roving Tabindex Support | `<status>` | `<tabs/menus/comboboxes>` |
| Pre-Mounted `aria-live` Status & Alert Announcements | `<status>` | `<live region behavior>` |
```
