# Interface Craft & HIG Audit Report

**Target:** `<path or UI module>`
**Surface Mode:** `Operate` | `Read` | `Persuade` | `Experience`
**Mode:** `Script (`audit_interface_craft.py`)` | `Manual Static Inspection`

## Craft & Ergonomics Inventory

| Check Area | Target State | Notes |
| :--- | :--- | :--- |
| **Tap Targets & ContentShape** | `>= 44x44pt` touch / `>= 24x24px` web | `<Pass / Fail / Partial>` |
| **Viewport & Layout Safety** | `100svh`/`100dvh` (no `100vh` trap) | `<Pass / Fail>` |
| **Motion & Reduced-Motion** | Compositor-only + `@media (prefers-reduced-motion)` | `<Pass / Fail>` |
| **Glass / Transparency Fallback** | High-contrast text + `prefers-reduced-transparency` | `<Pass / Fail / N/A>` |
| **State Coverage** | Loading / Empty / Error / Focus-visible | `<Pass / Partial>` |

## Findings

| Severity | Rule / Hazard | Location | Remediation |
| :--- | :--- | :--- | :--- |
| `P1` / `P2` | `<rule-id>` | `<file:line>` | `<concrete CSS/JSX/SwiftUI fix>` |

## Verification

- Auditor command (`<PY> <skill-dir>/scripts/audit_interface_craft.py <target> --json`): `<exit code & count | UNVERIFIED>`
- Rendered browser / Simulator tactile check: `<PASS / UNVERIFIED>`
