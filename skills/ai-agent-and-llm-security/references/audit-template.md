# AI Agent & LLM Security Audit Template

```markdown
# AI Agent & LLM Security Audit Report

- **Target:** `<prompts, orchestrator, tool handlers, RAG layer, or UI renderer>`
- **Mode:** `Audit (Read-Only) | Harden`
- **Verification Tool:** `<scripts/audit_agent_surface.py | Adversarial Tests | Static Review>`

---

## Critical Security Defects (`P0` / `P1`)

| Severity | Location (`file:line`) | Risk Class | Observed Defect | Concrete Remediation |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Prompt Injection / Tool AuthZ / XSS / SSRF / Secret Exposure / Unbounded Loop>` | `<exact evidence>` | `<deterministic code fix>` |

---

## Trust-Boundary & Control Scorecard

| Control | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Limits |
| :--- | :---: | :--- |
| Control vs. Untrusted Data Separation | `<status>` | `<prompt/RAG wrappers>` |
| Server-Side Tool AuthZ & Arg Validation | `<status>` | `<tenant/path/SSRF guards>` |
| Secrets Excluded From Prompts & Logs | `<status>` | `<env/redaction status>` |
| Output-Sink Sanitization (DOM/SQL/Shell) | `<status>` | `<sanitizer/parameterization>` |
| Step, Token & Rate Bounds | `<status>` | `<max_steps / max_tokens / timeout>` |
| Adversarial + Benign Regression Suite | `<status>` | `<tests executed or UNVERIFIED>` |
```
