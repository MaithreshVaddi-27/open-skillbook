# Tool Contracts, Consolidation & Error Recovery

## 1. The Consolidation & Token-Efficiency Rules

1. **Design For Model Cognition, Not 1:1 Database Tables:** Models waste steps and hit token caps chaining `find_user -> get_team -> list_subscriptions -> get_invoice`. Merge frequent read sequences into one bounded workflow tool when an actor routinely needs them together.
2. **Close Schemas & Constrain Formats:** Provide explicit `enum` values, `minimum`/`maximum` bounds (`limit` 1..100), and `format`/regex/unit examples (`timeout_seconds`, not ambiguous `timeout`).
3. **Return Compact Task-Relevant Views:** Omit huge internal metadata arrays, raw base64 blobs, or stack frames by default. Include `truncated: true`, `total_count`, and `next_cursor` or a `detail_level: "summary" | "full"` switch.

---

## 2. Self-Correcting Tool Errors

Compare how an agent reacts to two failure responses:

| Weak Error Response | Agent Behavior | Self-Correcting Error Response |
| :--- | :--- | :--- |
| `"400 Bad Request"` | Guesses random parameter changes 4 times in a loop | `"date_from '2026/12/01' is invalid. Use ISO format YYYY-MM-DD (e.g. '2026-12-01')."` |
| `"Permission denied"` | Retries identical call or tries unrelated workarounds | `"Action 'delete_workspace' requires role 'owner' (current role: 'member'). Ask the user or stop."` |
| `"File too large"` | Keeps reading the same huge file | `"File is 18,400 lines (> 800-line tool cap). Re-call with start_line and end_line."` |
