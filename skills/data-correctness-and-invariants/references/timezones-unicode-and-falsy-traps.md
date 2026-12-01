# Timezones, DST, Unicode & Zero/Falsy Traps

## 1. Timezone & Calendar Correctness
- **UTC for Past Events (`timezone.utc`):** Never use Python `datetime.utcnow()` (produces timezone-naive objects that raise `TypeError` or mis-shift when mixed with aware datetimes). Use `datetime.now(timezone.utc)`.
- **Wall Clock + IANA Zone for Future Appointments:** A recurring `09:00` standup in `America/New_York` must stay `09:00` local across DST transitions and legislative zone updates—do not precompute a fixed UTC instant years ahead.
- **JS Date-Only String Trap:** `new Date("2026-03-01")` parses as **UTC midnight**, which renders as **Feb 28 evening** in Americas timezones (`UTC-5`). Keep date-only fields as plain `"YYYY-MM-DD"` calendar strings or format explicitly in UTC.
- **Monotonic Elapsed Timers:** Measure timeouts/latencies with monotonic clocks (`time.monotonic()` / `performance.now()`), never wall-clock `time.time()` / `Date.now()` which jump backward on NTP/DST shifts.

---

## 2. Unicode, String Length & Case Comparison
- **Code Units vs. Graphemes vs. Bytes:** `"👨‍👩‍👧".length` is `8` in JS UTF-16 (`"e\u0301".length === 2`). Use `Intl.Segmenter` when truncating visible characters so emojis/combining marks are never split mid-glyph into mojibake, and count UTF-8 bytes when enforcing DB column byte caps.
- **Unicode-Aware Case Folding:** Python `"straße".lower()` stays `"straße"`, whereas `"straße".casefold() == "strasse".casefold()` (`True`). Normalize Unicode (`NFKC`/`NFC`) cleanly before uniqueness comparisons on handles/usernames when policy allows.

---

## 3. Falsy Overwrite Bugs (`0`, `0.0`, `""`, `False`)
- In Python: use `val if val is not None else default`, never `val or default`.
- In JS/TS: use nullish coalescing `val ?? default` (handles `0`/`""`/`false` properly), never `val || default`.
