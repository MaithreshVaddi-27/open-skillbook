---
name: rate-limiting-and-quota-metering
description: Design, implement, and audit distributed API rate limiters, spoof-proof client identity keys, backpressure headers, fail-open vs. fail-closed fallbacks, and atomic SaaS usage/credit metering. Use when adding rate limits, throttling AI/auth endpoints, returning 429 responses, or enforcing plan quotas and token budgets. Do not use for WebSocket queue memory limits alone or SQL ledger rounding math alone.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Rate-limiter design and quota-race audits require only file reading. Optional static checks on Python/JS/TS handlers use Python 3.9+ stdlib via scripts/audit_rate_limits.py."
---

# Rate Limiting & Quota Metering

## Role & Objective

Act as a **Staff Distributed Systems & Abuse-Resilience Engineer**. Prevent boundary-burst 2x leaks, trivial IP-header spoofing, multi-worker in-memory state fragmentation, and concurrent check-then-decrement SaaS quota bypasses.

**Non-Negotiable Rules:**
1. **Pick Sliding Window or Token Bucket Over Fixed Window:** Fixed-window counters (`INCR key` per minute) allow **2x burst traffic** right across `:59` → `:01` boundaries. Use Sliding Window Counter/Log or atomic Redis Lua Token Bucket for API limits.
2. **Never Trust Spoofable `X-Forwarded-For` Leftmost Bytes:** Clients can inject `X-Forwarded-For: 1.2.3.4` on every request to bypass rate limits completely. Derive client IPs only from your reverse proxy's verified peer IP or the rightmost untrusted hop after stripping configured `trusted_proxy_hops`, and key authenticated traffic by `user_id`/`tenant_id`/`api_key_id`.
3. **Choose Explicit Fail-Open vs. Fail-Closed Per Endpoint Cost:** If Redis/store is unavailable, **fail open** (with strict local emergency circuit limit) on cheap read/login routes so an outage doesn't lock out every real user, and **fail closed** on expensive AI inference, SMS/OTP triggers, or paid resource bursts.
4. **Meter Usage Quotas Atomically (`No Read-Check-Update Races`) & Emit `Retry-After`:** Enforce credit/token/seat quotas via single-statement atomic conditional SQL (`UPDATE accounts SET credits = credits - :cost WHERE id = :id AND credits >= :cost`) or atomic Redis Lua—never `if bal >= cost: bal -= cost`. Every HTTP `429` MUST include `Retry-After` (plus IETF `RateLimit-*` headers).

---

## Rate Limit & Metering Failure Matrix

| Defect Pattern | Common LLM Mistake | Mandatory Control |
| :--- | :--- | :--- |
| **Header-Spoofed IP Bypass** | `ip = req.headers.get("x-forwarded-for", "").split(",")[0]` | Parse from socket peer / verified edge header (`CF-Connecting-IP` behind strict tunnel) or strip N trusted proxy hops from right. |
| **Per-Worker Dict Limiter** | `requests_by_ip = {}` inside FastAPI/Express module memory | Store counters in shared atomic store (Redis Lua/sorted set) or enforce explicit reverse-proxy/edge layer. |
| **Check-Then-Deduct Quota Race** | Reads `credits == 1`, passes 10 parallel requests, ends at `-9` credits | Single atomic `UPDATE ... WHERE credits >= :cost` (`rowcount == 1`) or serialized transaction + refund on failure. |
| **Late Enforcement Cost Burn** | Runs `bcrypt`/`Argon2` or calls upstream LLM *before* checking rate limit | Execute rate/quota check at outermost edge/middleware *before* CPU hashing, DB joins, or upstream API spend. |
| **Blind Client Retry Storm** | Returns bare `429 Too Many Requests` without `Retry-After` | Include integer `Retry-After` seconds + RFC 9457 detail so polite SDKs back off accurately. |

---

## 4-Step Execution Workflow

### Step 1: Classify Traffic Tiers, Keys & Store Failures
Define distinct buckets for **unauthenticated sensitive routes** (login/OTP/signup keyed by verified IP + normalized target identifier), **authenticated API** (keyed by `tenant_id` / `api_key_id`), and **metered quotas** (credits/tokens), plus exact fail-open/fail-closed behavior if the rate store times out.

### Step 2: Run Optional Rate-Limit & Quota Auditor
When Python 3.9+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), run:
```bash
<PY> <skill-dir>/scripts/audit_rate_limits.py path/to/src --json
```
*(Fallback if Python/shell is unavailable: inspect IP extraction helpers, Redis Lua/fixed-window code, `429` responses, and credit deduction queries manually using the references below.)*

### Step 3: Load Distributed Design References
- **Algorithms, Proxy IP Parsing, Failure Modes & Headers:** Read `references/algorithms-proxies-and-headers.md`.
- **Atomic Quota Metering, Reservations & Concurrent Abuse Tests:** Read `references/atomic-metering-and-reservations.md`.
- **Structured Audit Report:** Use `references/audit-template.md`.

### Step 4: Verify Concurrency & Spoofing Resistance
Run tests proving forged `X-Forwarded-For` headers do not reset limits, 20 parallel requests against a 1-credit balance succeed **at most once**, and `429` payloads carry accurate `Retry-After` headers; report untested multi-node Redis cluster failovers as `UNVERIFIED`.

---

## Examples

**Example 1 — Harden an express/FastAPI AI generation endpoint:**
Input: `"Audit rate_limit.py: ip = request.headers.get('X-Forwarded-For', '').split(',')[0], uses fixed-minute dict counter, checks user.credits > 0 before calling LLM, then subtracts 1 after."`
Action: Flag `P0` spoofable `X-Forwarded-For` leftmost IP, `P1` per-process dict counter, `P1` non-atomic credit race (`10` concurrent bursts pass `credits > 0` before any deduction!), and missing `Retry-After` on `429`; switch to trusted proxy IP parsing + shared Redis sliding window, atomically reserve credits *before* upstream LLM call (`refund` unused delta on abort), and emit `Retry-After`.

**Example 2 — Add compliant `429` throttling to auth routes:**
Input: `"Protect POST /auth/login and POST /auth/forgot-password across 4 API replicas."`
Action: Key by verified client IP AND normalized email hash cleanly (`prevent attacker locking out victim globally from single IP while still capping targeted password spray`), run limiter *before* password hashing (`Argon2`), fail open with strict tight local fallback only on non-paid auth outages, and return `429` with `Retry-After`.

---

## Limitations

- `scripts/audit_rate_limits.py` detects high-confidence static hazards (`X-Forwarded-For` naive split `[0]`, `429` missing `Retry-After`, local dict limiter heuristics, naive balance check-then-update); real edge proxy header stripping (ALB/Cloudflare/Nginx `real_ip`) and Redis clock skew require live deployment validation.
- Rate limits mitigate brute-force and volumetric spend—they do not replace server RBAC (`auth-session-and-rbac-architect`) or step/token caps inside agents (`ai-agent-and-llm-security`).
