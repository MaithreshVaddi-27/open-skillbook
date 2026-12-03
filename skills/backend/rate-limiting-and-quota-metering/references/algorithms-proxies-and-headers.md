# Algorithms, Proxy IP Extraction & Response Headers

## 1. Choosing the Right Limiting Algorithm

| Algorithm | Burst Behavior | Memory / Redis Cost | Best Fit |
| :--- | :--- | :--- | :--- |
| **Fixed Window (`INCR`)** | **2x boundary burst bug** across `:59 -> :01` | Tiny (`O(1)`) | Coarse internal safeguards only; avoid on strict public/LLM budgets. |
| **Sliding Window Counter** | Smooth weighted blend of previous + current bucket (`<= ~1%` error) | Tiny (`2` keys via atomic Lua) | Default general API & auth protection. |
| **Token Bucket / GCRA** | Controlled burst allowance + steady refill rate | Tiny (`2` fields: tokens + timestamp) | Webhook delivery, API SDK tiers with legitimate micro-bursts. |
| **Distributed Semaphore** | Bounds *simultaneous* in-flight jobs (`<= 3` concurrent exports) | Small (lease sorted set with TTL) | Heavy CPU/PDF/LLM endpoints where concurrency hurts more than RPS! |

---

## 2. Trusted Proxy Client-IP Extraction & Headers

- **Never Parse Leftmost `X-Forwarded-For[0]`:** Any caller can send `X-Forwarded-For: fake-ip` and the upstream proxy *appends* the real socket IP on the **right**.
- **Correct Extraction:** Count configured trusted proxies (`N` hops: Cloudflare + ALB = 2) and pick `hops[-N]` from the right, OR use your platform's edge-overwritten non-spoofable header behind an authenticated origin firewall.
- **Standard Response Headers:** Always send `Retry-After: <seconds>` on `429`, plus `RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset` (`delta-seconds`) so compliant clients back off cleanly without retry storms.
