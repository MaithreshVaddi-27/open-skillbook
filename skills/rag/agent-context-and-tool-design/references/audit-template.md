# Agent Context & Tool Design Audit Template

```markdown
# Agent Context & Tool Design Report

- **Target:** `<tool schemas, MCP registry, orchestrator loop, compaction prompt>`
- **Active Tools Count:** `<N tools>` (`<= 15` target per role)
- **Verification Tool:** `<scripts/audit_tool_schemas.py | Trajectory Review | Static Review>`

---

## Schema & Context Degradation Findings (`P0` / `P1`)

| Severity | Tool / Stage | Defect Class | Observed Evidence | Concrete Remediation |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<tool_name / prompt>` | `<Tool Bloat / Missing Desc / Unbounded Output / Opaque Error / Compaction Loss>` | `<exact issue>` | `<deterministic fix>` |

---

## Context & Contract Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Workflow-Consolidated Tool Count (`<= 15`) | `<status>` | `<tool inventory & overlaps>` |
| Complete Parameter Descriptions, Units & Enums | `<status>` | `<schema coverage>` |
| Bounded Paginated Tool Outputs (`limit`/`cursor`) | `<status>` | `<payload caps>` |
| Actionable Self-Correcting Tool Error Messages | `<status>` | `<error recovery hints>` |
| Observation Masking & Loss-Safe Compaction State | `<status>` | `<failed-path preservation>` |
```
