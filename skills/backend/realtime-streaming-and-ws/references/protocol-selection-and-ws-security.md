# Protocol Selection, WebSocket Security & Session Revocation

## 1. Transport Decision Rules

Pick the **least stateful** protocol that satisfies the latency and directionality constraints:

| Criterion | SSE (`text/event-stream`) | WebSocket (`ws://` / `wss://`) | Short/Long Polling |
| :--- | :--- | :--- | :--- |
| **Data Direction** | Server → Client (+ normal HTTP requests back) | Full-duplex Client ↔ Server | Client → Server request/response |
| **Browser Cookie / Auth** | Standard HTTP middleware, headers, CORS | Upgrade handshake only (no CORS preflight!) | Standard HTTP |
| **Built-In Resume** | Native `EventSource` `Last-Event-ID` header | Manual sequence numbers & replay protocol | Cursor / `?since=` query parameter |
| **Binary Payloads** | Text/UTF-8 (base64 overhead for binary) | Native binary frames | Native JSON / binary |
| **Ideal Fit** | LLM streaming, notifications, build logs, price tickers | Collaborative docs, chat, live audio/telemetry, games | Infrequent background status checks |

---

## 2. WebSocket Security Rules (Preventing CSWSH & Stale Auth)

1. **Cross-Site WebSocket Hijacking (`Origin` Enforcement):**
   - Browsers do **not** run CORS preflight on `new WebSocket(...)` and **do** send cookies (`SameSite=Lax` can still miss top-level/subdomain scenarios depending on deployment, and cookie-authenticated sockets trust ambient credentials).
   - Always validate `Origin` strictly against an exact host allowlist (`https://app.example.com`) during the Upgrade handshake *before* `accept()`. Never trust `Origin` substrings (`origin.endswith("example.com")` matches `evil-example.com`).
2. **Authenticate Before `accept()` & Keep Secrets Out of URLs:**
   - Authenticate during HTTP Upgrade (`cookie + Origin`, `Sec-WebSocket-Protocol` subprotocol token only if unavoidable, or an opaque **single-use 30s ticket** minted via authenticated `POST /ws-ticket`).
   - Avoid putting long-lived JWTs/API keys in `?token=...` query strings—they leak in server access logs, proxy logs, and browser history.
   - Always verify JWT signatures with pinned `algorithms=[...]`, `issuer`, `audience`, and `exp`.
3. **Enforce Mid-Connection Revocation:**
   - HTTP auth checks run once at handshake! If a user logs out, changes password, or gets removed from a workspace, open sockets keep receiving broadcasts unless actively closed.
   - Subscribe each worker/socket registry to a revocation channel (`user:{id}` / `org:{id}` permission version) OR re-check session validity on periodic heartbeats/token refresh messages, closing unauthorized sockets with code `4001` / `1008`.
4. **Authorize Per-Channel & Per-Message:**
   - Never let a client join room `"org:456"` or publish messages without server-side tenant membership verification on every subscribe/send event.
