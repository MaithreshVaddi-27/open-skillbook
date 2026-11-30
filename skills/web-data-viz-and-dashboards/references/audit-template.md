# Web Data Visualization & Dashboard Audit Template

Use this structure when auditing dashboards, charts, KPI cards, and data tables.

```markdown
# Data Visualization & Dashboard Report

- **Target:** `<components, chart configs, or pages>`
- **Mode:** `Audit (Read-Only) | Design | Implement`
- **Library / Surface:** `<SVG/HTML | Recharts | Chart.js | ECharts | TanStack Table | Other>`

---

## Findings by Severity

| Severity | Location (`file:line`) | Category | Issue | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `<path:line>` | `<Chart Choice / Scale / Palette / A11y Fallback / Table Overflow / Edge State>` | `<evidence>` | `<actionable fix>` |

---

## Accessibility & Edge-State Checklist
- **Colorblind-Safe + Non-Color Encoding:** `PASS | FAIL | UNVERIFIED`
- **Screen-Reader Data Parity (`<table>` fallback / keyboard series):** `PASS | FAIL | UNVERIFIED`
- **Tap & Keyboard Tooltip Support:** `PASS | FAIL | UNVERIFIED`
- **`tabular-nums` + Units/Timezones:** `PASS | FAIL | UNVERIFIED`
- **Loading / Empty / Zero / Sparse / Partial-Error States:** `PASS | FAIL | UNVERIFIED`
```
