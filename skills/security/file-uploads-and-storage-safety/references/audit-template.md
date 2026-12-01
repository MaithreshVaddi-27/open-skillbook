# File Uploads & Storage Safety Audit Template

```markdown
# File Uploads & Storage Safety Report

- **Target:** `<upload endpoints, presigned handlers, extractors, media workers, or download routes>`
- **Mode:** `Audit (Read-Only) | Harden`
- **Verification Tool:** `<scripts/audit_upload_paths.py | Adversarial Payload Tests | Static Review>`

---

## Critical Storage & Parser Defects (`P0` / `P1`)

| Severity | Location (`file:line`) | Vector | Observed Defect | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Zip Slip / SVG XSS / Header-Only MIME / Missing Size Cap / Presigned Scope>` | `<exact evidence>` | `<deterministic fix>` |

---

## Lifecycle Security Scorecard

| Stage & Control | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Hard Streaming Byte Caps Before RAM Buffering | `<status>` | `<middleware/config limits>` |
| Magic-Byte Sniffing + Server-Generated Keys | `<status>` | `<no user filename in keys/paths>` |
| Archive Containment (`Zip Slip`, Symlinks, Ratio Caps) | `<status>` | `<canonical path + byte/count bounds>` |
| Image Pixel Caps & EXIF/Metadata Stripping | `<status>` | `<re-encode + pixel limit>` |
| Isolated Delivery (`nosniff`, `attachment`, Sandbox Origin) | `<status>` | `<headers + origin separation>` |
| Presigned Quarantine & AuthZ Verification | `<status>` | `<content-length-range + tenant check>` |
```
