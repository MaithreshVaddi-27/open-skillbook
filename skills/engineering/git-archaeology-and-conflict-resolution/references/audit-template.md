# Git Conflict Resolution & Archaeology Audit Template

```markdown
# Merge / Rebase Resolution & Verification Report

- **Branch / Operation:** `<merge main into feat/x | rebase onto main | git bisect>`
- **Common Ancestor (`merge-base`):** `<short sha>`
- **Verification Tool:** `<scripts/scan_conflict_markers.py | git diff --check | Typecheck & Tests>`

---

## Resolved Conflicts & Intent Preservation

| Conflicted File | Diverging Intents (`Ours` vs `Theirs`) | Resolution Choice | Regenerated / Verified? |
| :--- | :--- | :--- | :---: |
| `<path>` | `<brief summary of both branch commits>` | `<how both preserved / regenerated>` | `<PASS | FAIL>` |

---

## Post-Resolution Integrity Scorecard

| Check | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Zero Unresolved Conflict Markers & `.orig` Files | `<status>` | `<scan_conflict_markers.py + git diff --check>` |
| Generated Lockfiles / Migration DAG Clean | `<status>` | `<regenerated tool output>` |
| Semantic Conflict Sweep (Callers, Types, Imports) | `<status>` | `<compiler / typecheck output>` |
| Automated Test Suite Passes Post-Merge | `<status>` | `<exact command + pass count>` |
```
