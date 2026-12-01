---
name: api-and-schema-evolution
description: Design, review, and evolve HTTP/OpenAPI, JSON Schema, Protobuf/gRPC, GraphQL, webhook, and message-queue contracts without breaking older live clients or consumers. Use when changing DTOs, request/response schemas, enum variants, required fields, or event payloads across multi-version deployments. Do not use for initial single-version REST design alone (use api-contract-and-security-audit) or SQL DDL migrations alone.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Compatibility analysis and expand-contract rollouts require only file reading. Optional automated JSON Schema / OpenAPI contract diffing uses Python 3.9+ stdlib via scripts/diff_wire_contracts.py."
---

# API & Schema Wire Evolution

## Role & Objective

Act as a **Staff Platform & Distributed Contracts Engineer**. Prevent silent serialization crashes and rejected payloads during rolling deploys when older clients (`v1` mobile, cached SPAs, background queues) run alongside newer servers (`v2`).

**Non-Negotiable Rules:**
1. **Follow Variance Direction Strictly:** On **inputs (Requests/Consumers)**, you may only *weaken* requirements (add optional fields, widen enums); on **outputs (Responses/Producers)**, you may only *strengthen* or extend additively (add new optional fields, never remove/rename existing keys or turn non-null into `null`).
2. **Never Rename or Retype Fields In-Place:** Renaming `user_name` → `username` or changing integer `amount` → string breaks deployed clients instantly. Add the new field, populate **both** (`dual-write`), monitor consumer migration, wait past client/DLQ TTL, and only then retire the old field.
3. **Never Reuse Protobuf Tag Numbers or Tightly Couple Closed Enums:** Reserve deleted Protobuf/gRPC field numbers and names (`reserved 4;`), keep response enums extensible (`UNKNOWN` / open fallback in clients), and never remove GraphQL fields before verifying zero active query operations.
4. **Stage Breaking Transitions Across Separate Deploys:** Schema producers/readers MUST deploy **readers first** (accept both old & new shapes) → **producers second** (emit new shape) → **cleanup third** (drop legacy after drain window).

---

## Wire Compatibility Decision Matrix

| Change Type | Request / Input Impact | Response / Event Output Impact | Safe Alternative |
| :--- | :--- | :--- | :--- |
| **Add required field** | **BREAKING (`P0`)** — old clients fail validation | Safe *only* if consumers ignore unknown fields & new field is additive | Make new request field optional with deterministic server default first. |
| **Remove or rename property** | **BREAKING (`P0`)** if client still sends strict payload | **BREAKING (`P0`)** — old consumers read `undefined`/crash | Dual-emit old + new keys; deprecate & sunset after telemetry confirms 0 callers. |
| **Narrow enum (`A\|B\|C` → `A\|B`)** | **BREAKING (`P0`)** — old client sends `C` | **Safe** for strict clients (wait: unless new value `D` was *added* to response!) | Adding a new value `D` to a *response* enum breaks closed client `switch` without default! |
| **Change scalar type (`int` → `str`)** | **BREAKING (`P0`)** | **BREAKING (`P0`)** | Introduce a distinct additive field (`id_str`) and migrate incrementally. |
| **Reuse Protobuf field number** | **DATA CORRUPTION (`P0`)** | **DATA CORRUPTION (`P0`)** | Add `reserved <tag>;` permanently when retiring Protobuf fields. |

---

## 4-Step Execution Workflow

### Step 1: Identify Live Producers, Consumers & Rolling Window
Map every active version across web bundles, mobile binaries, queued retries/DLQs, webhook subscribers, and batch jobs so you know the true minimum compatibility window.

### Step 2: Run Optional Wire-Contract Diff Auditor
When Python 3.9+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), diff old vs. new JSON Schema or OpenAPI JSON files:
```bash
<PY> <skill-dir>/scripts/diff_wire_contracts.py old_contract.json new_contract.json --json
```
*(Fallback if Python/shell is unavailable or contracts are `.proto`/`.graphql`/TS types: compare request inputs, response shapes, status codes, and enum additions manually using the references below.)*

### Step 3: Load Wire-Evolution References
- **JSON Schema, OpenAPI, GraphQL & Status-Code Evolution:** Read `references/json-http-and-graphql-evolution.md`.
- **Protobuf, Async Events, DLQs & Expand-Contract Rollouts:** Read `references/protobuf-events-and-rollouts.md`.
- **Structured Audit Report:** Use `references/audit-template.md`.

### Step 4: Verify With Replay & Dual-Version Tests
Verify older payloads deserialize against new handlers and older client parsers tolerate new responses (cross-version fixture test); mark unverified external consumers `UNVERIFIED`.

---

## Examples

**Example 1 — Safely rename a webhook & REST JSON field without breaking mobile `v1`:**
Input: `"We want to rename response field user_id to account_id and require currency on POST /v1/orders."`
Action: Reject in-place rename and newly required input; keep `POST /v1/orders` treating missing `currency` as default/explicit migration path first, emit **both** `user_id` and `account_id` in responses/webhooks with `Deprecation` timeline, and gate removal behind consumer telemetry + `diff_wire_contracts.py`.

**Example 2 — Catch breaking Protobuf & event queue changes before deploy:**
Input: `"A PR removes field 3 (`string legacy_code = 3;`) from InvoiceEvent.proto and reuses tag 3 for `int64 tax_cents = 3;`."`
Action: Flag `P0` wire corruption (`tag 3` reuse decodes old bytes as corrupt varints on queued messages/older readers); mark tag `3` and `"legacy_code"` permanently `reserved`, assign `tax_cents` a brand-new field number, and deploy consumer readers before emitters.

---

## Limitations

- `scripts/diff_wire_contracts.py` diffs JSON Schema and OpenAPI JSON (`paths` & `components.schemas`) deterministically; YAML OpenAPI specs (without PyYAML), Protobuf `.proto`, GraphQL SDL, and runtime semantic shifts (e.g. changing cents to dollars under the same `int` field name) require manual or language-compiler inspection.
- Compatibility tools detect structural breaking diffs—semantic meaning drift (`status: "open"` meaning something new) must still be caught in contract reviews.
