# Responsive & Internationalized Layout Audit Template

Use this structure when reporting responsive layout, container query, and RTL/multilingual findings.

```markdown
# Responsive & i18n Layout Report

- **Target:** `<CSS, Tailwind, templates, or URL>`
- **Mode:** `Audit (Read-Only) | Fix | Build`
- **Locale Scope:** `<LTR only | LTR + RTL (ar/he) | Global>`
- **Verification Method:** `<scripts/audit_css_layout.py | Static Code Inspection | Browser (widths tested)>`

---

## Findings by Severity

| Severity | Location (`file:line`) | Category | Observed Pattern | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `<path:line>` | `<Overflow (100vw/nowrap) | Fixed Height Clip | Physical Direction | Order Mismatch>` | `<snippet>` | `<logical/fluid replacement>` |

---

## Verification & Unverified Limits
- **Static CSS Audit:** `<counts / clean>`
- **Rendered Overflow (`scrollWidth === clientWidth` at 320/375/768/1440px):** `PASS | FAIL | UNVERIFIED (No Browser)`
- **WCAG `1.4.12` Text Spacing & `dir="rtl"` Visual Check:** `PASS | FAIL | UNVERIFIED (No Browser)`
```
