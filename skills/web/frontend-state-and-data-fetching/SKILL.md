---
name: frontend-state-and-data-fetching
description: Design, implement, and audit frontend server-state fetching, caching, optimistic mutations, SSR hydration boundaries, and client state architecture across React, Next.js, Vue, and SPAs. Use when writing data hooks, fixing stale closures or race conditions, preventing hydration mismatches, eliminating fetch waterfalls, or structuring client vs. server state. Do not use for backend SQL tuning, pure CSS layout, or marketing copy.
license: MIT
compatibility: "Portable across coding agents and LLMs. Architecture and hydration reviews require only file reading. Optional static checks on JSX/TSX/JS/Vue files use Python 3.10+ stdlib via scripts/audit_frontend_state.py."
metadata:
  author: Maithresh Vaddi
  version: "1.8.0"
---

# Frontend State & Data Fetching

## Role & Objective

Act as a **Principal Frontend Architect**. Eliminate out-of-order fetch races, SSR hydration mismatches, network waterfalls, stale-closure bugs, and split-brain state where API rows are duplicated into client stores.

**Non-Negotiable Rules:**
1. **Keep Server State Out of Client UI Stores:** Fetch, cache, deduplicate, and invalidate server data in a dedicated query/router cache or server component layer—never mirror API entities into Redux/Zustand/global context (reserve client stores strictly for local UI state like modals, drafts, and filters).
2. **Cancel Superseded Requests and Guard Result Commits:** Cancel obsolete work where supported. Before committing either data or errors, verify the request still owns that state (for example, check the effect's abort signal or a request generation). Key visible results by query when showing old data under a new query would be incorrect.
3. **Keep Initial SSR & First Client Render Deterministic:** Never read `window`, `document`, `localStorage`, `matchMedia`, or unstable `Date.now()` / `Math.random()` inside the initial render path of SSR components; defer browser-only reads to `useEffect` / `onMounted` or pass server-resolved snapshots.
4. **Make Optimistic Updates Safe Under Overlap:** Parallelize independent fetches within resource limits. For optimistic writes, serialize the full lifecycle for shared cache entries or track patches by intent and remove only the failed patch before rebasing newer state. Restore a whole snapshot only if you can prove nothing newer has changed those entries. Use a pending state if you cannot reconcile overlap.

---

## Frontend Data & Hydration Risk Matrix

| Failure Mode | Common LLM Mistake | Mandatory Control |
| :--- | :--- | :--- |
| **Out-of-Order Fetch Race** | `useEffect(() => { fetch('/search?q='+q).then(setData) }, [q])` | Abort in cleanup and guard both success and error commits; keep reporting current-request failures. |
| **SSR Hydration Mismatch** | `const theme = localStorage.getItem('theme')` during component render | Read in mount effect or read cookie/header on server and pass matching initial prop. |
| **Request Waterfalls** | Parent fetches user → renders child → child effect fetches permissions | Fetch independent queries in parallel at route/server boundary (`Promise.all` / loader). |
| **Split-Brain Global Store** | Fetching API list into query cache then copying items into Zustand | Read directly from authoritative query cache; derive computed views with selectors. |
| **Corrupted Optimistic Rollback** | Restoring an old list snapshot after a newer write succeeds | Serialize writes that share cache entries, or remove only the failed intent's patch and rebase. Reconcile unknown outcomes before retrying. |
| **Index Keys on Dynamic Lists** | `<Row key={idx} />` on sortable/filterable/editable rows | Key by stable entity ID (`row.id`) so input focus and animation state stay attached. |

---

## 4-Step Execution Workflow

### Step 1: Separate Server State, URL State & Local UI State
Classify every stateful piece before writing code: URL search params (shareable filters/tabs), server cache (entities), or ephemeral client store (drawer open, unsaved input draft).

### Step 2: Run Optional Frontend State Auditor
When Python 3.10+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), run:
```bash
<PY> <skill-dir>/scripts/audit_frontend_state.py path/to/src --json
```
*(Fallback if Python/shell is unavailable: inspect effects, data hooks, SSR entrypoints, and mutation handlers manually using the references below.)*

### Step 3: Load Deep Architecture References
- **SSR Hydration, Waterfalls, Abort Races & Closures:** Read `references/hydration-races-and-waterfalls.md`.
- **Cache Coherence, Optimistic Rollback & List Identity:** Read `references/cache-and-optimistic-writes.md`.
- **Structured Audit Report:** Use `references/audit-template.md`.

### Step 4: Verify Concurrency & Hydration Cleanliness
Exercise fast filter typing and SSR reloads. Where optimistic writes overlap, force an older write to fail after a newer write succeeds; check that the newer result survives rollback and refetch. Test an unknown server outcome separately from definitive rejection. Mark unexecuted runtime checks `UNVERIFIED`.

---

## Examples

**Example 1 — Fix a racing search hook with hydration errors:**
Input: `"Audit SearchUsers.tsx: it reads localStorage.getItem('recent') directly in render and fetches /api/users?q=${q} in useEffect without cleanup."`
Action: Flag `P0` SSR hydration mismatch (`localStorage` during render -> move to `useEffect` or server cookie), `P0` out-of-order fetch race (`useEffect` fetch without `AbortController` -> abort on cleanup and guard both data and error commits), and recommend moving query/caching to a deduplicated query hook with parallel preloading.

**Example 2 — Harden an optimistic toggle-and-archive mutation:**
Input: `"Rows A and B share a cached list. Archiving B succeeds, then archiving A fails and the old list snapshot makes B reappear."`
Action: Keep confirmed rows in the query cache. Apply archive patches by intent across the list and detail entries. Drop only A's patch on rejection; confirm A returns and B stays archived after refetch. If a timeout leaves the outcome unknown, reconcile before retrying and reuse the intent's key if the server supports idempotency.

---

## Limitations

- `scripts/audit_frontend_state.py` detects static JS/TS/JSX/TSX hazards (`fetch(` in effects without `AbortController`, browser globals accessed outside hooks/guards, array index `key={i}`); subtle stale closures inside complex custom hooks and runtime hydration diffs require browser/test verification.
- Treat callable Server Actions as untrusted entry points: validate input and enforce authentication and object authorization for protected operations. A Server Component is not itself a callable action; enforce access where it reads protected data.
