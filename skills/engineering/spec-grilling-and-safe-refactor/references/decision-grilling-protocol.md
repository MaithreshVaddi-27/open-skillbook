# Decision-Tree Grilling Protocol (Portable Across Any Agent)

## 1. Two-Door Triage Filter (Ask Less, Hit Harder)

Before asking any question, classify each ambiguity:

| Door Type | Examples | Action |
| :--- | :--- | :--- |
| **Repo-Answerable** | Framework, DB engine, existing auth scheme, error format, test runner | **NEVER ASK.** Read the codebase first and match existing conventions. |
| **Two-Way Door (Reversible)** | Internal helper names, copy phrasing, local UI state structure, file splits | **DO NOT STALL.** Pick the cleanest default, note it briefly, and keep moving. |
| **One-Way Door (Irreversible / High Cost)** | Multi-tenancy key (`user_id` vs `org_id`), breaking public API shape, hard delete vs soft archive, billing ownership, sync vs async workflow contract | **GRILL BEFORE CODING.** Resolve each branch before writing schema/contracts. |

---

## 2. Branch-by-Branch Grilling Rules

1. **Order Dependencies Top-Down:** Resolve upstream constraints first (e.g., data ownership / tenancy before permission roles before UI controls) because upstream answers often eliminate downstream questions automatically.
2. **Always Bring a Concrete Recommendation:** Never ask an open-ended `"How should we handle permissions?"`. Ask `"Should deleted workspaces soft-archive (recommended: preserves audit/invoice foreign keys for 90 days) or cascade-delete immediately?"`.
3. **Cap Questions Per Turn (`1–3` Closely Related Decisions Max):** Group only tightly related branches or ask one highest-impact decision first when answers unlock/prune the tree.
4. **Lock Decisions Explicitly:** Summarize settled assumptions (`Agreed Contract`) before transitioning into implementation so nothing drifts silently mid-build.
