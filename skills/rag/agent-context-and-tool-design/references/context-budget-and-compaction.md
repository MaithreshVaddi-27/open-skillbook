# Context Budgets, Masking, Compaction & Subagent Isolation

## 1. Four Mitigations for Context Degradation

- **Observation Masking (Cheapest Win):** Replace verbose raw stdout/HTML/JSON tool outputs from earlier completed turns with concise references (`"[omitted 4,200-byte search result from turn 4 — 3 matching IDs recorded below]"`), keeping recent turns verbatim.
- **Role-Scoped Tool Loading:** Give planning/review roles read-only tools and specialized workers only their slice's tools so unused schemas don't tax attention.
- **Pin Attention Anchors (Start & End):** Put system invariants at the top and the active checklist / current objective / recent failures near the end—never let critical rules sit unread inside a 50K middle history.
- **Partition With Subagents Cleanly:** Delegate broad multi-file search or independent module work to fresh subagents *only* when the parent doesn't need every intermediate raw line; require structured evidence (paths, symbols, command results) rather than vague prose.

---

## 2. Loss-Safe Compaction Checklist

Before compacting a long conversation, preserve 4 explicit buckets cleanly:
1. **Objective & Constraints:** What done looks like and user prohibitions.
2. **Verified State:** Exact modified file paths, schema IDs, and last **real** passing/failing test outputs.
3. **Rejected / Failed Approaches:** What failed and *why*—so the post-compaction agent does not retry the exact same broken path!
4. **Next Concrete Step:** Single unambiguous next action.
