# REST, HTTP/JSON & GraphQL Contract Standards

## 1. REST Resource & Status Code Discipline
- **Nouns, Not Verbs:** `/v1/orders`, `/v1/orders/{orderId}/cancellations` (avoid `/v1/getOrderById`).
- **Accurate HTTP Semantics:**
  - `200 OK` (read/update), `201 Created` (with `Location` header for new resources), `202 Accepted` (async job queued), `204 No Content` (delete with empty body).
  - `400 Bad Request` (malformed syntax), `401 Unauthorized` (missing/invalid auth), `403 Forbidden` (authenticated but lacks permission), `404 Not Found` (also safe default instead of `403` when hiding resource existence from unauthorized callers), `409 Conflict` (state/uniqueness conflict), `422 Unprocessable Content` (semantic validation error), `429 Too Many Requests` (with `Retry-After`).

## 2. RFC 9457 Problem Details Error Envelope
Always return structured, consistent errors (`Content-Type: application/problem+json`)—never raw stack traces or inconsistent `{ error: "..." }` vs `{ message: "..." }` shapes. See `assets/problem-details.example.json`.
- Include `type`, `title`, `status`, `detail` (safe user-facing text), `instance`/`request_id`, and optional field-level `errors[]` (`{ pointer, message }`).

## 3. Pagination & Filtering
- **Prefer Cursor Pagination** for growing/mutable lists (`?cursor=...&limit=25`, cap `limit <= 100`, deterministic tie-breaker sort like `(created_at DESC, id DESC)`). Offset pagination drifts when rows insert/delete and degrades at deep offsets.
- Reject unknown sort/filter fields against an explicit allowlist.

## 4. Idempotency & Backward Compatibility
- Support `Idempotency-Key` headers on retry-sensitive `POST` mutations (payments, order creation, webhook triggers), storing `(key, request_hash, response)` so replays with the same payload return the cached response and mismatched payloads return `409`/`422`.
- **Additive-Only Evolution:** Adding optional fields or new enum consumers safely is backward-compatible; renaming/removing fields, tightening validation, or changing types requires a new version (`/v2/`) or documented deprecation window (`Sunset` header).

## 5. GraphQL Safeguards
- Bound query depth and complexity/cost; enforce pagination (`first`/`after` capped) on every connection/list field.
- Solve N+1 queries with batching (`DataLoader` per request); never share per-user loaders across requests.
- Return domain errors cleanly and enforce per-field/resolver authorization, not just top-level query auth.

## 6. Contract Before/After Calibration

| Defect | Broken Output | Top-1% Contract Output |
| :--- | :--- | :--- |
| **Inconsistent Error** | `200 OK { "ok": false, "err": "bad" }` | `422` + `application/problem+json` (`type`, `title`, `status`, `detail`, `errors[]`) |
| **Drifting Pagination** | `?page=40&limit=500` (`OFFSET 20000`) | `?cursor=eyJ...&limit=50` capped `<=100`, ordered by `(created_at DESC, id DESC)` |
| **Unsafe Retry** | `POST /charges` creates duplicate charge on timeout retry | Requires `Idempotency-Key`, returns stored result on matching hash or `409` on mismatch |
