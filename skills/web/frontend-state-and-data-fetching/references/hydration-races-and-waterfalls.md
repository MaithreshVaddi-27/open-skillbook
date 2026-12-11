# SSR Hydration, Fetch Races & Stale Closures

## 1. Preventing Out-of-Order Race Conditions

When a user types `"react"` quickly, request `q=r` may take `450ms` while `q=react` finishes in `80ms`. Without cancellation, `q=r` resolves last and replaces `"react"` results with stale `"r"` rows!

**Mandatory Pattern:**
```ts
useEffect(() => {
  const controller = new AbortController();
  setError(null);
  fetch(`/api/search?q=${encodeURIComponent(query)}`, { signal: controller.signal })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
    .then((data) => {
      if (!controller.signal.aborted) setItems(data.items);
    })
    .catch((err) => {
      if (!controller.signal.aborted) setError(err);
    });
  return () => controller.abort();
}, [query]);
```
Cleanup aborts the request and marks this effect instance stale. Check that marker immediately before every async success or error commit; abort alone cannot stop a continuation already in flight. If stale rows must never render under a new query, also key result state by query and render only a matching result. A managed query cache can own these guarantees; verify its query keys and stale-result behavior.

---

## 2. Eliminating SSR Hydration Mismatches & Waterfalls

| Trap | Fix |
| :--- | :--- |
| Reading `window.innerWidth`, `localStorage`, or `navigator` during initial render | Initialize with safe SSR default; read browser APIs inside `useEffect` / `onMounted` or pass cookie/Client Hint from server. |
| Formatting dates/numbers with locale defaults on server vs browser timezone | Pin explicit locale + timezone or format relative timestamps after mount. |
| Sequential `await getUser()` then `await getBilling()` in server loaders | Kick off independent promises together (`const [user, billing] = await Promise.all([...])`). |
| Calling `useState(props.value)` and expecting prop updates to sync | Derive directly from `props.value`, or reset state via component `key={entity.id}`. |
