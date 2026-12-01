# JSON, OpenAPI, HTTP & GraphQL Compatibility Laws

## 1. Request vs. Response Asymmetry (Postel Meets Type Theory)

Remember which direction breaks whom during a rolling deployment:
- **Requests (Server reads what old clients send):** Adding a new *optional* property is safe. Adding a new *required* property, renaming a query parameter, tightening `maxLength`/`minimum`, or removing an old enum input **breaks older live clients**.
- **Responses (Old clients read what new servers send):** Adding a new *optional* property (when clients ignore unknown keys) is safe. Removing/renaming an existing key, flipping a previously guaranteed value to `null`/omitted, returning a brand-new HTTP status code (e.g., `409` where clients only expect `400`/`200`), or adding an **unhandled new enum case** to an old closed client switch **breaks older live clients**.

---

## 2. Format-Specific Traps

| Surface | Hidden Breakage | Rule |
| :--- | :--- | :--- |
| **JSON (`null` vs omitted)** | Changing `{ "phone": "" }` or omitted key to `{ "phone": null }` crashes `phone.trim()` | Never introduce `null` onto a previously non-nullable scalar key without a versioned opt-in or new field. |
| **OpenAPI `additionalProperties: false` on Clients** | Old strict generated SDK throws validation error when server adds a new response key | Know whether live SDKs run strict response deserializers before adding keys directly to shared DTOs. |
| **GraphQL** | Removing field or adding non-nullable `!` to an existing input breaks persisted client queries | Mark fields `@deprecated(reason: "...")`, check operation usage logs before deletion, keep new inputs nullable. |
| **Pagination & Sort Keys** | Changing default sort order or cursor encoding silently duplicates/skips pages across deploys | Keep existing cursor format readable by the new decoder across the rollout window. |
