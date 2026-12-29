# DST Gap/Fold & Month-End Anchor Rules

## 1. Month-End Anchor Drift
- **Broken (iterative):** `d = add_month(d)` turns `2026-01-31 → 2026-02-28 → 2026-03-28`.
- **Fixed (anchored):** compute `(year, month)` then `day = min(anchor_day, calendar.monthrange(year, month)[1])` → `2026-01-31 → 2026-02-28 → 2026-03-31`.

## 2. Detecting DST Gaps & Ambiguous Repeats (`zoneinfo`)
Given local naive `dt` and `tz = ZoneInfo(zone)`:
- Create `d0 = dt.replace(tzinfo=tz, fold=0)` and `d1 = dt.replace(tzinfo=tz, fold=1)`.
- Round-trip to UTC and back: if `d0.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None) != dt`, then `dt` is a **nonexistent spring-forward gap**.
- If `d0.utcoffset() != d1.utcoffset()`, then `dt` is an **ambiguous fall-back repeated wall time** (must declare `fold=0` or `fold=1`).
