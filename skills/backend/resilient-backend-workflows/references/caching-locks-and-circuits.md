# Caching, Fencing Locks, Circuit Breakers & Shutdown

## 1. Cache Correctness & Stampede Defense
- **Cache-Aside Writes:** Update DB first -> invalidate or write-through cache (avoid updating cache *before* DB commit fails).
- **Stampede Protection:** Combine **TTL jitter** (`ttl * (1 + rand(0..0.15))`), **singleflight coalescing** (one in-flight DB fetch per key per process), and optional soft/hard expiry (`stale-while-revalidate`).
- **Cache Penetration Protection:** Cache `null` / `"not found"` sentinel briefly (`30–60s`) for repeated nonexistent ID lookups (or guard with allowlist/Bloom filter).
- **Eviction & Serialization Safety:** Never share mutable references in-memory without copy/immutability, and choose explicit Redis `maxmemory-policy` (`allkeys-lru` for pure cache; **`noeviction`** on instances holding queues/locks/sessions—never mix volatile queues with LRU eviction!).

---

## 2. Distributed Locks With Fencing Tokens
A plain TTL lock (`SET key token NX PX 10000`) **cannot prevent corruption** if Worker A pauses (GC/CPU stall) past TTL, Worker B acquires the lock, and Worker A wakes up and overwrites Worker B's write.
- **Correct Pattern:** Have the lock/coordination store return a monotonically increasing `fencing_token` (e.g., `INCR` / Raft index), pass `fencing_token` on every storage write, and enforce `WHERE last_token < $new_token` at the DB/storage layer.

---

## 3. Timeouts, Circuit Breakers & Graceful Drain
- **Deadline Propagation:** Enforce explicit `connect` + `read` + overall budget timeouts (`total_budget >= sum(retries)`? No—keep overall request deadline shorter than client patience, skipping retries when remaining deadline is too small).
- **Circuit Breaker:** Trip `open` on sustained dependency failure rate -> fast-fail with fallback/degraded response instead of filling thread/connection pools -> probe cautiously in `half-open`.
- **Graceful Shutdown (`SIGTERM`):** Flip `/readyz` to `503` -> stop pulling new queue jobs -> await in-flight tasks up to `grace_period < orchestrator kill timeout` -> flush metrics & close DB/Redis connections.
