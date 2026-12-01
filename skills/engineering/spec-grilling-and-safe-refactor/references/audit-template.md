# Spec Grilling & Safe Refactor Brief Template

```markdown
# Architecture Decision & Refactor Brief

- **Target:** `<feature spec, module, or legacy boundary>`
- **Mode:** `Pre-Build Grilling | Incremental Refactor | Strangler Cutover`

---

## 1. One-Way-Door Decisions Resolved

| Branch / Question | Settled Decision | Rationale & Blast Radius | Reversible Later? |
| :--- | :--- | :--- | :---: |
| `<e.g. Tenancy scope>` | `<e.g. workspace_id on all domain tables>` | `<eliminates cross-org joins later>` | `No (High cost)` |

*(Reversible defaults chosen without blocking: `<list brief defaults>`.)*

---

## 2. Caller Graph & Characterization Baseline

- **Discovered Callers / Consumers:** `<list files, routes, cron jobs, webhooks; flag any dynamic reflection>`
- **Safety-Net Characterization Tests:** `<exact command executed on unmodified code + PASS | UNVERIFIED>`

---

## 3. Incremental Slice & Cleanup Plan

| Step | Change Scope | Verification Gate | Cleanup / Rollback |
| :---: | :--- | :--- | :--- |
| `1` | `<seam extraction / shadow read>` | `<tests + parity check>` | `<revert adapter / disable shadow>` |
| `Final` | `<remove legacy shim + dead tests>` | `<full CI suite PASS>` | `<complete>` |
```
