# Spec Grilling & Safe Refactor Brief Template

```markdown
# Architecture Decision & Refactor Brief

- **Target:** `<feature spec, module, or legacy boundary>`
- **Mode:** `Pre-Build Grilling | Incremental Refactor | Strangler Cutover`

---

## 1. Contract Decisions

| Branch / Question | Agreed or Open | Recommendation and Alternative | Affected Work |
| :--- | :--- | :--- | :--- |
| `<contract>` | `<agreed decision or unresolved question>` | `<tradeoff>` | `<work allowed or blocked>` |

*(Reversible defaults chosen without blocking: `<list brief defaults>`.)*

---

## 2. Caller Graph & Characterization Baseline

- **Discovered Callers / Consumers:** `<list files, routes, cron jobs, webhooks; flag any dynamic reflection>`
- **Characterization baseline:** `<command on unchanged production code and PASS, FAIL, or UNVERIFIED; affected work blocked if not PASS>`

---

## 3. Incremental Slice & Cleanup Plan

| Step | Change Scope | Verification Gate | Cleanup / Rollback |
| :---: | :--- | :--- | :--- |
| `1` | `<seam extraction / shadow read>` | `<tests + parity check>` | `<revert adapter / disable shadow>` |
| `Optional cleanup` | `<keep the compatibility path unless removal is authorized and usage/deprecation evidence supports it>` | `<required checks cover the removal>` | `<recovery plan, or why cleanup is deferred>` |
```
