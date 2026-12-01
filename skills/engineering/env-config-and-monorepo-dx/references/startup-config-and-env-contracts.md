# Fail-Fast Startup Config & `.env.example` Contracts

## 1. Centralized Config Rules

1. **Single Authoritative Config Module:** Read `os.environ` / `process.env` in ONE startup module (`config.py` / `env.ts`) and pass typed config objects into services—never call raw `os.getenv(...)` deep inside domain handlers where defaults conflict silently.
2. **Collect All Missing Errors Together:** Validate the entire required schema at boot and raise one concise error listing **every** missing or invalid variable (`Missing/invalid env: DATABASE_URL, STRIPE_WEBHOOK_SECRET`) rather than crashing five times one-by-one.
3. **Never Trust Raw String Booleans/Numbers:**
   - `"false"`, `"0"`, and `"no"` are **truthy strings** in Python/JS! Parse booleans with explicit allowlists (`true`/`1`/`yes` vs `false`/`0`/`no`; reject gibberish on boot).
   - Fail cleanly on non-numeric integers (`PORT="abc"`).
4. **Separate Build-Time vs Runtime Config:** In SSR/frontend apps, never expose server secrets through public `NEXT_PUBLIC_` / `VITE_` prefixes.

---

## 2. `.env.example` Synchronization Contract

- Document every non-defaulted env key in `.env.example` with realistic format examples (`PORT=8000`, `DATABASE_URL=postgresql://localhost:5432/app_dev`), **never live tokens**.
- Distinguish clearly between `# Required` and `# Optional (default: ...)` variables so new engineers can boot locally in `< 2 minutes`.
