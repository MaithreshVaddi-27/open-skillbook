# Event Loops, Connection Pooling & Bounded Concurrency

## 1. Async Event-Loop Blocking Rules (Python `asyncio` & Node.js)
Single-threaded event loops multiplex thousands of concurrent sockets only when every wait yields to the loop:
- **Forbidden Inside `async def` / `async function`:**
  - `time.sleep(...)` (use `await asyncio.sleep(...)` or test event barriers),
  - synchronous `requests.*` / `urllib.request` (use `httpx.AsyncClient` / `aiohttp` / `fetch`),
  - `fs.readFileSync` / `fs.writeFileSync` / synchronous `subprocess.run` on request paths,
  - CPU-intensive loops (`Argon2`, `bcrypt`, `zlib`, large PDF parsing, multi-MB `JSON.parse`) — offload to thread/worker pools.

---

## 2. Bounded Fan-Out & Backpressure
- **Replace Sequential `await` Waterfalls:** If 50 independent calls run sequentially at `40ms` each (`2.0s`), run with bounded concurrency (`10` slots -> `~200ms`).
- **Always Bound Concurrency:** `asyncio.gather(*(fetch(x) for x in items))` or `Promise.all(items.map(fetch))` over `10,000` items opens `10,000` simultaneous sockets. Use `asyncio.Semaphore(N)` / `TaskGroup` with queue workers or Node `p-limit(N)`.
- **Explicit Pool Lifecycle:** Instantiate HTTP (`httpx.AsyncClient`, `undici` Agent) and DB pools once at application startup and close cleanly on shutdown; configure explicit pool `max_connections` + `acquire_timeout`.
