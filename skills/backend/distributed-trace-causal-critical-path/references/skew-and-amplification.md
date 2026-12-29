# Clock Skew, N+1 Waterfalls & Retry Storms

## 1. Clock-Skew Detection & Bounds

Cross-host NTP drift produces impossible parent/child timestamps:
- **Child starts before parent:** `child.start < parent.start` (negative pre-call gap).
- **Child ends after parent:** `child.end > parent.end` (impossible for synchronous RPC unless fire-and-forget).
- **Minimum network RTT floor:** if `child.start - parent.start < 0` on a remote host, compute the implied minimum offset `delta >= parent.start - child.start` and **do not subtract raw cross-host timestamps** without reporting the uncertainty band.

## 2. N+1 Serial Waterfall Signatures

- **Signature:** `>= 5` sibling spans calling the exact same `service:operation` where each starts at or after the previous finishes (`next.start >= prev.end`).
- **Distinction:** `5` *parallel* calls (`max(end) - min(start) ≈ single_call`) are a fan-out batch, **not** a serial waterfall (though still watch downstream saturation / connection-pool exhaustion!).
- **Remediation:** SQL `WHERE id = ANY($1)` / `DataLoader` batching, bulk RPC endpoint, or bounded parallel fan-out (`semaphore` + timeout budget).

## 3. Retry-Storm & Amplification Diagnosis

- **Signature:** `>= 3` sibling spans sharing `(service, operation)` with `status == "ERROR"` (often with exponentially or linearly spaced timestamps, or tight constant intervals with no jitter!).
- **Compound hazard:** retries at layer `L1` (3×) × `L2` (3×) × `L3` (3×) amplify a single brownout into `27×` backend load!
- **Fixes:** retry only at **one** layer (or propagate a shared retry budget), add **full jitter**, honor `Retry-After` / circuit-break on sustained `503`/`429`, and verify downstream operations are idempotent before retrying mutations.

## 4. Missing-Instrumentation Blind Spots

A large `self_ms` gap inside an RPC handler does **not** automatically mean slow CPU. Check for uninstrumented:
- DB/HTTP connection-pool acquisition wait,
- thread/worker queue delay before handler start,
- DNS/TLS handshake outside client span,
- JSON/protobuf serialization or GC stop-the-world pauses.
