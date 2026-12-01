# Backpressure, Heartbeats, Reconnect Jitter & SSE Resume

## 1. Slow-Consumer Protection (Never Let One Client OOM the Server)

Calling `await asyncio.gather(*(ws.send(msg) for ws in clients))` or pushing straight to an unbounded socket write buffer lets one stalled mobile client accumulate megabytes in RAM or stall every healthy subscriber in a synchronous loop.

**Mandatory Bounded Delivery Pattern:**
1. Give every connected client a bounded outbound queue (`maxsize = 64..512`, or byte budget) drained by a dedicated writer task with a strict write timeout (`e.g. 5s`).
2. Choose an explicit overflow policy per message type:
   - **Latest-state snapshots** (stock quote, progress %, cursor position): **coalesce / drop oldest** so clients always catch up to current state.
   - **Ordered state deltas / chat events**: **disconnect slow consumer** (`1008` / `1013 Try Again Later`) so it reconnects and resyncs from DB/snapshot cursor rather than silently dropping middle events.
3. Enforce `max_message_size` (`e.g. 64 KiB` for chat/JSON commands) at the WebSocket server frame layer so clients cannot push 100 MB frames.

---

## 2. Heartbeats, Ghost Connections & Idle Drain

- Send periodic server pings / SSE comment keepalives (`: keepalive\n\n`) every `15s–25s` (shorter than common `60s` ALB/Nginx/NAT idle timeouts).
- Enforce a `pong` / read deadline (`e.g. 2x heartbeat interval`): half-open TCP drops on mobile networks never emit FIN packets, so without read timeouts ghost sockets leak file descriptors and memory indefinitely.
- On `SIGTERM` deploy drain: stop accepting new upgrades, broadcast a `reconnect` hint or close sockets cleanly (`1001 Going Away`) staggered over `5s–15s` so clients spread out reconnect load.

---

## 3. Client Reconnect Math & Resume Semantics

1. **Exponential Backoff + Jitter:**
   - Formula: `delay = min(max_delay_ms, base_ms * (2 ** attempt)) * uniform(0.5, 1.0)` (full/equal jitter).
   - Reset `attempt = 0` **only** after the connection stays healthy for a stabilization threshold (e.g., `10s`), not immediately on `onopen` (otherwise immediate server auth/kick loops hammer the backend at `base_ms`).
2. **Idempotent Resume Cursor:**
   - **SSE:** Always emit monotonic `id: <seq>` on events; read `Last-Event-ID` header on reconnect and replay missed events or return an explicit `event: resync` frame instructing the client to refetch a fresh snapshot.
   - **WebSockets:** Include monotonic `seq` / `cursor` per room; track highest applied `seq` on the client to ignore duplicates on reconnect.
   - **Client Cancellation (LLM Streams):** Always hook server abort signals (`request.is_disconnected()` / `req.on('close')`) to abort the upstream model generation call so cancelled tabs stop burning inference tokens.
