# API & Schema Wire Evolution Audit Template

```markdown
# Wire Compatibility & Schema Evolution Report

- **Target:** `<OpenAPI JSON, JSON Schemas, DTOs, Protobufs, GraphQL SDL, Event Envelopes>`
- **Compared Versions:** `<baseline ref -> candidate ref>`
- **Verification Tool:** `<scripts/diff_wire_contracts.py | Cross-Version Fixture Tests | Static Review>`

---

## Breaking Compatibility Hazards (`P0` / `P1`)

| Severity | Contract / Field | Direction | Breaking Change Detected | Safe Expand-Contract Plan |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<endpoint/event/field>` | `<Request / Response / Event>` | `<removed key / newly required / type narrow / tag reuse>` | `<3-deploy sequence or additive alternative>` |

---

## Evolution Safety Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Additive-Only / Contravariant Request Discipline | `<status>` | `<no newly required inputs / tightened rules>` |
| Non-Breaking Response & Event Outputs | `<status>` | `<no removed/renamed/null-flipped keys>` |
| Safe Enum & Protobuf Tag Reservation | `<status>` | `<unknown fallback / reserved tags>` |
| 3-Deploy Rollout & Queue/DLQ TTL Alignment | `<status>` | `<reader-first deploy order>` |
| Cross-Version Fixture / Replay Tests | `<status>` | `<executed tests or UNVERIFIED>` |
```
