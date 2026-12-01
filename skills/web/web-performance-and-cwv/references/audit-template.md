# Web Performance & Core Web Vitals Audit Template

```markdown
# Web Performance & CWV Audit Report

- **Target:** `<URL, templates, entrypoints, bundle config, static assets>`
- **Thresholds:** `LCP <= 2.5s | INP <= 200ms | CLS <= 0.1`
- **Verification Tool:** `<scripts/audit_web_perf.py | Lighthouse | Bundle Analyzer | Static Review>`

---

## Critical Performance Findings (`P0` / `P1`)

| Severity | Location (`file:line`) | Impacted Metric | Observed Anti-Pattern | Concrete Optimization |
| :---: | :--- | :---: | :--- | :--- |
| `P0/P1` | `<path:line>` | `<LCP / INP / CLS / Bundle>` | `<exact evidence>` | `<deterministic fix>` |

---

## Performance Scorecard

| Area | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Measured / Static Evidence |
| :--- | :---: | :--- |
| LCP Discovery & Priority (`fetchpriority="high"`, eager hero) | `<status>` | `<hero image & format status>` |
| Layout Stability (`width`/`height`, fonts, reserved slots) | `<status>` | `<CLS risk check>` |
| Main-Thread & Third-Party Script Safety (INP) | `<status>` | `<sync scripts / long tasks>` |
| Code-Splitting & Tree-Shakeable Imports | `<status>` | `<heavy barrel / lazy chunk status>` |
| Compression & Immutable Asset Caching | `<status>` | `<Cache-Control + Brotli/gzip>` |
```
