# AI Slop Audit & Cleanup Report Template

Use this structure in `audit` mode or as a summary after `clean` mode.

```markdown
# AI Slop Audit & Cleanup Report

- **Target:** `<files, repo path, or pasted text>`
- **Mode:** `Audit (Read-Only) | Clean (In-Place)`
- **Surfaces Inspected:** `<Prose/Docs | Code/Comments | UI | Commits>`
- **Verification Tool:** `<scripts/scan_slop.py | Static Inspection>`

---

## Critical Integrity & Code Slop (`P0` / `P1`)

| Severity | Location (`file:line`) | Category | Observed Slop / Defect | Fix / Status |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Swallowed Error / Stub / Unverified Claim>` | `<snippet>` | `<explicit fix>` |

---

## Prose, Comment & UI Slop (`P2` / `P3`)

| Location (`file:line`) | Pattern | Before | After / Recommendation |
| :--- | :--- | :--- | :--- |
| `<path:line>` | `<Staged Opener / Narrator Comment / Hype Vocab / UI Cliché>` | `"<original>"` | `"<cleaned>"` |

---

## Preservation & Verification Check
- **Code Blocks, Paths, URLs & Numbers Intact:** `PASS | FAIL`
- **Build / Tests After Cleanup:** `<exact command + result, or N/A (prose only) / UNVERIFIED>`
```
