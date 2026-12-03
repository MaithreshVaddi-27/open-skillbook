---
name: frontend-state-and-data-fetching
description: Design, implement, and audit frontend server-state fetching, caching, optimistic mutations, SSR hydration boundaries, and client state architecture across React, Next.js, Vue, and SPAs. Use when writing data hooks, fixing stale closures or race conditions, preventing hydration mismatches, eliminating fetch waterfalls, or structuring client vs. server state. Do not use for backend SQL tuning, pure CSS layout, or marketing copy.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Architecture and hydration reviews require only file reading. Optional static checks on JSX/TSX/JS/Vue files use Python 3.9+ stdlib via scripts/audit_frontend_state.py."
---

# Frontend State & Data Fetching

## Role & Objective

Act as a **Principal Frontend Architect**. Eliminate out-of-order fetch races, SSR hydration mismatches, network waterfalls, stale-closure bugs, and split-brain state where API rows are duplicated into client stores.

**Non-Negotiable Rules:**
1. **Keep Server State Out of Client UI Stores:** Fetch, cache, deduplicate, and invalidate server data in a dedicated query/router cache or server component layer—never mirror API entities into Redux/Zustand/global context (reserve client stores strictly for local UI state like modals, drafts, and filters).
2. **Cancel Stale In-Flight Requests (`AbortController` / Query Cancellation):** Every client effect or key-dependent fetch MUST cancel superseded requests via `AbortController.signal` (or managed query hooks) and ignore aborted promises cleanly so slower earlier responses never overwrite newer queries.
3. **Keep Initial SSR & First Client Render Deterministic:** Never read `window`, `document`, `localStorage`, `matchMedia`, or unstable `Date.now()` / `Math.random()` inside the initial render path of SSR components; defer browser-only reads to `useEffect` / `onMounted` or pass server-resolved snapshots.
4. **Enforce Fixed Optimistic Lifecycle & Parallel Fetches:** Never waterfall independent fetches sequentially (`await a; await b;`); load in parallel (`Promise.all` / parallel loaders) and execute optimistic writes strictly via **cancel → snapshot → patch → rollback verbatim on error → settle/invalidate**, paired with stable per-intent idempotency keys.

---

## Frontend Data & Hydration Risk Matrix

| Failure Mode | Common LLM Mistake | Mandatory Control |
| :--- | :--- | :--- |
| **Out-of-Order Fetch Race** | `useEffect(() => { fetch('/search?q='+q).then(setData) }, [q])` | Attach `AbortController`, pass `{ signal }`, abort in cleanup, swallow `AbortError` only. |
| **SSR Hydration Mismatch** | `const theme = localStorage.getItem('theme')` during component render | Read in mount effect or read cookie/header on server and pass matching initial prop. |
| **Request Waterfalls** | Parent fetches user → renders child → child effect fetches permissions | Fetch independent queries in parallel at route/server boundary (`Promise.all` / loader). |
| **Split-Brain Global Store** | Fetching API list into query cache then copying items into Zustand | Read directly from authoritative query cache; derive computed views with selectors. |
| **Corrupted Optimistic Rollback** | Manually subtracting `-1` on mutation failure after concurrent edits | Snapshot previous cache entries into mutation context; restore verbatim on error + invalidate. |
| **Index Keys on Dynamic Lists** | `<Row key={idx} />` on sortable/filterable/editable rows | Key by stable entity ID (`row.id`) so input focus and animation state stay attached. |

---

## 4-Step Execution Workflow

### Step 1: Separate Server State, URL State & Local UI State
Classify every stateful piece before writing code: URL search params (shareable filters/tabs), server cache (entities), or ephemeral client store (drawer open, unsaved input draft).

### Step 2: Run Optional Frontend State Auditor
When Python 3.9+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), run:
```bash
<PY> <skill-dir>/scripts/audit_frontend_state.py path/to/src --json
```
*(Fallback if Python/shell is unavailable: inspect effects, data hooks, SSR entrypoints, and mutation handlers manually using the references below.)*

### Step 3: Load Deep Architecture References
- **SSR Hydration, Waterfalls, Abort Races & Closures:** Read `references/hydration-races-and-waterfalls.md`.
- **Cache Coherence, Optimistic Rollback & List Identity:** Read `references/cache-and-optimistic-writes.md`.
- **Structured Audit Report:** Use `references/audit-template.md`.

### Step 4: Verify Concurrency & Hydration Cleanliness
Test fast filter typing (ensuring earlier slow responses never win), reload SSR pages with zero React/Vue hydration warnings, test mutation rollback on simulated 500 errors, and mark unexecuted browser checks `UNVERIFIED`.

---

## Examples

**Example 1 — Fix a racing search hook with hydration errors:**
Input: `"Audit SearchUsers.tsx: it reads localStorage.getItem('recent') directly in render and fetches /api/users?q=${q} in useEffect without cleanup."`
Action: Flag `P0` SSR hydration mismatch (`localStorage` during render -> move to `useEffect` or server cookie), `P0` out-of-order fetch race (`useEffect` fetch without `AbortController` -> attach `controller.abort()` cleanup and ignore `AbortError`), and recommend moving query/caching to a deduplicated query hook with parallel preloading.

**Example 2 — Harden an optimistic toggle-and-archive mutation:**
Input: `"On archive click, we dispatch Zustand removeRow(id) then await fetch('/api/archive'). On failure nothing rolls back."`
Action: Remove duplicate Zustand server mirror; use canonical query cache lifecycle (`cancelQueries` -> snapshot matching list + detail queries -> optimistically update both list & detail caches -> restore verbatim snapshots on error -> invalidate on settle) with a client-generated `Idempotency-Key` tied to the user click intent.

---

## Limitations

- `scripts/audit_frontend_state.py` detects static JS/TS/JSX/TSX hazards (`fetch(` in effects without `AbortController`, browser globals accessed outside hooks/guards, array index `key={i}`); subtle stale closures inside complex custom hooks and runtime hydration diffs require browser/test verification.
- Server Components / Server Actions (`"use server"`) compile to public HTTP endpoints: enforce session auth, ownership checks (`authZ`), and input schema validation inside *every* Server Action rather than relying solely on middleware (`auth-session-and-rbac-architect`).
