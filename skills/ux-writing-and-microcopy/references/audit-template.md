# UX Writing & Microcopy Audit Template

Use this structure in `audit` mode or as a concise summary after copy rewrites.

```markdown
# UX Writing & Microcopy Report

- **Target:** `<components, templates, or locale files>`
- **Mode:** `Audit (Read-Only) | Rewrite`
- **Tone Context:** `<Routine | Onboarding/Empty | Error Recovery | Destructive/Financial>`

---

## Prioritized Copy Findings

| Severity | Location (`file:line`) | Issue Type | Current Copy | Recommended Copy (`What -> Why -> How` / Action Verb) |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `<path:line>` | `<Generic CTA / Vague Error / Blaming / Concatenated i18n / Unsafe Confirm>` | `"<current>"` | `"<exact replacement>"` |

---

## i18n & Terminology Consistency Checks
- **Concatenated / Fragmented Strings:** `<list file:line or None observed>`
- **Inconsistent Entity Nouns:** `<e.g., Workspace vs Team across files, or None observed>`
- **Owner Confirmation Needed:** `<any pricing, SLA, or legal copy requiring product/legal sign-off>`
```
