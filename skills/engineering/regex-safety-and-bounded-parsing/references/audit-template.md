# Regex Safety & Bounded Parsing Audit Report

**Target:** `<path or component>`
**Mode:** `Script (`audit_regex_and_parsing.py`)` | `Manual Static Inspection`

## Pattern & Parser Inventory

| Location | Pattern / Parser Type | Untrusted Input? | Length / Depth Cap | Engine Risk |
| :--- | :--- | :--- | :--- | :--- |
| `<file:line>` | `<regex / YAML / XML / custom>` | `Yes / No` | `<bytes, depth>` | `<P0/P1/Safe>` |

## Findings

| Severity | Rule / Hazard | Location | Remediation |
| :--- | :--- | :--- | :--- |
| `P0` / `P1` | `<rule-id>` | `<file:line>` | `<rewrite / escape / safe loader / depth cap>` |

## Adversarial Verification

- ReDoS near-match probe (e.g., `N = 20,000` mismatching string): `<elapsed ms | Not run>`
- Deep nesting / DTD rejection check: `<PASS / FAIL / N/A>`
- Auditor command (`<PY> <skill-dir>/scripts/audit_regex_and_parsing.py <target> --json`): `<exit code & count | UNVERIFIED>`
