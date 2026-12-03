# Browser Storage Quotas, Corruption & Schema Migrations

## Storage Engine Tradeoffs

| Store | Sync / Async | Typical Limit | Eviction Behavior | Best Use |
| :--- | :--- | :--- | :--- | :--- |
| **`localStorage`** | Synchronous (blocks UI thread) | ~5 MiB UTF-16 | Survives restarts; throws `QuotaExceededError` fast; throws `SecurityError` in strict contexts | Tiny preferences, UI toggles (`< 50 KB`) |
| **`sessionStorage`** | Synchronous | ~5 MiB per tab | Cleared when tab/window closes (preserved across same-tab reloads) | Single-tab multi-step form drafts |
| **`IndexedDB`** | Asynchronous | Origin quota (~10%–60% free disk; tighter in Private mode) | Subject to LRU origin eviction under disk pressure unless `navigator.storage.persist()` granted | Structured offline caches, queued mutations, rich drafts |
| **`Cache API`** | Asynchronous | Origin quota | Managed alongside Service Worker / origin LRU | Static GET asset responses (never store per-user private API responses without vary/logout purge) |

## Safe Versioned Wrapper Pattern (`localStorage` / `sessionStorage`)

```ts
interface VersionedEntry<T> {
  v: number;
  data: T;
}

export function readSafeStorage<T>(
  key: string,
  version: number,
  fallback: T,
  migrate?: (oldData: unknown, oldVersion: number) => T
): T {
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw) as Partial<VersionedEntry<unknown>>;
    if (typeof parsed !== "object" || parsed === null || typeof parsed.v !== "number") {
      return fallback;
    }
    if (parsed.v === version) return (parsed.data as T) ?? fallback;
    return migrate ? migrate(parsed.data, parsed.v) : fallback;
  } catch {
    return fallback;
  }
}

export function writeSafeStorage<T>(key: string, version: number, data: T): boolean {
  try {
    window.localStorage.setItem(key, JSON.stringify({ v: version, data }));
    return true;
  } catch {
    // Handles QuotaExceededError and SecurityError in restricted environments
    return false;
  }
}
```

## IndexedDB Migration Checklist

1. Pass a constant positive integer version (`indexedDB.open("app-db", DB_VERSION)`).
2. Inside `onupgradeneeded(event)`, inspect `event.oldVersion` and apply additive `if (oldVersion < 2)` blocks sequentially; check `db.objectStoreNames.contains(...)` before `createObjectStore`.
3. Immediately after `onsuccess`, attach:
   ```ts
   db.onversionchange = () => {
     db.close();
     onStaleTabNotice?.();
   };
   ```
4. Attach `request.onblocked` so a newly opened tab informs the user (or closes competing connections via `BroadcastChannel`) instead of silently hanging loading spinners forever.
5. Include `signOut` cleanup that deletes or namespaces per-tenant databases/keys (`tenantId:key`) so account switching cannot cross-contaminate data.
