# Feature Flags & Experimentation Audit Template

```markdown
# Feature Flags & Experimentation Audit Report

- **Target:** `<flag wrappers, SSR hydration bootstrap, A/B assignment/telemetry, variant counts>`
- **Mode:** `Design | Hygiene Audit | Experiment Readout Check`
- **Verification Tool:** `<scripts/check_srm_and_flags.py | Dual-Branch Tests | Static Review>`

---

## Flag & Experiment Risks (`P0` / `P1`)

| Severity | Location / Experiment | Defect Class | Observed Evidence | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line or exp_id>` | `<SRM / Non-Deterministic Split / Client-Only Entitlement / SSR Flicker / Nesting>` | `<counts, p-value, or code>` | `<deterministic remediation>` |

---

## Control & Experiment Scorecard

| Check | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Numbers |
| :--- | :---: | :--- |
| Archetype Separation & Safe Offline Defaults | `<status>` | `<Release vs Kill-Switch vs Entitlement>` |
| SSR Snapshot Consistency (Zero Hydration Flicker) | `<status>` | `<request-scoped evaluation + SSR payload>` |
| Deterministic Salted Hashing + Entity Granularity | `<status>` | `<hash(salt + unit_id)>` |
| Dual-Branch Test Coverage (`ON` + `OFF` + Timeout) | `<status>` | `<tests executed or UNVERIFIED>` |
| SRM Check (`p >= 0.001`) | `<status>` | `<expected vs observed, chi2, p-value>` |
| Pre-Committed Horizon + Guardrail Metrics | `<status>` | `<error/latency/refund guardrails>` |
```
