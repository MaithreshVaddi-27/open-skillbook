# Design Tokens Audit & Output Template

Use this structure when reporting token audits or summarizing generated token systems. Never report contrast ratios that were not computed.

```markdown
# Design Tokens Architecture Report

- **Target:** `<token JSON, CSS files, or project root>`
- **Mode:** `Audit (Read-Only) | Generate | Migrate`
- **Format & Stack:** `<W3C DTCG 2025.10 | CSS Variables | Tailwind v4 @theme | Other>`
- **Verification Tool:** `<scripts/check_tokens.py | UNVERIFIED (No Python/Tool)>`

---

## Contrast Verification Results

| Foreground | Background | Ratio | Threshold | Status |
| :--- | :--- | :---: | :---: | :---: |
| `<token or color>` | `<token or color>` | `<e.g., 12.40:1 or UNVERIFIED>` | `4.5:1 / 3.0:1` | `PASS / FAIL / UNVERIFIED` |

---

## Token & Architecture Findings

| Severity | Location (`file:line` / key) | Issue | Concrete Fix |
| :---: | :--- | :--- | :--- |
| `P0/P1/P2` | `<path:line>` | `<e.g., broken alias, hardcoded #hex, missing dark-mode semantic override>` | `<exact token/CSS change>` |

---

## Verification Limits
- `<List any pairs over gradients/images, untested themes, or unexecuted contrast checks.>`
```
