# Cross-Tab Coordination & Offline Mutation Replay

## Preventing Split-Brain Across Open Tabs

- **`storage` event quirk:** `window.addEventListener("storage", ...)` only notifies **other** tabs, never the tab that performed `setItem`, and gives **zero** events for `IndexedDB`.
- **Single-leader background work (`Web Locks`):** Wrap IndexedDB queue drains or background token/cache sync inside `navigator.locks.request("app-outbox-drain", { ifAvailable: true }, async (lock) => { ... })` (falling back gracefully when `navigator.locks` is unavailable).
- **`BroadcastChannel` for live state invalidation:** Notify sibling tabs immediately after writes/deletes/logouts:
  ```ts
  const ch = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("app-sync") : null;
  ch?.postMessage({ type: "LOGOUT" });
  ```
  Always close channels cleanly on unmount/teardown.

## Safe Offline Outbox Rules

| Failure Mode | Why Client Clocks & Naive Queues Fail | Required Guardrail |
| :--- | :--- | :--- |
| **Duplicate submissions on reconnect** | Client times out waiting for HTTP 200 and replays POST on `online` event | Generate `clientMutationId = crypto.randomUUID()` when enqueuing; send as `Idempotency-Key` |
| **Silent data corruption from LWW clock skew** | Client device clock off by hours overwrites newer server edits | Send base server `version` / `ETag` (`If-Match`) and surface `409 Conflict` resolution UI |
| **Head-of-line blocking on `400`/`422`** | One invalid mutation stops every newer queued write permanently | Move permanent `4xx` validation/auth failures into a client dead-letter state and notify the user |
| **Infinite battery/quota drain offline** | Uncapped retry loop runs every second when offline | Use exponential backoff + jitter, listen to `online`/visibility changes, and cap pending queue size |
