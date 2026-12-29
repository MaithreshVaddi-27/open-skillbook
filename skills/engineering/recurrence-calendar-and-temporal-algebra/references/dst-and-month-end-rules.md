# DST Gap/Fold, RFC 5545 & Month-End Anchor Rules

## 1. Month-End Anchor Drift (The #1 Billing Bug)

- **Broken (iterative step):** `date = add_month(date)` permanently loses the anchor day:
  `2026-01-31 → 2026-02-28 → 2026-03-28 → 2026-04-28`.
- **Correct (anchored calculation):** Store `anchor_day = 31` immutably; compute every occurrence directly from `(start_year, start_month + k)`:
  `day = min(anchor_day, calendar.monthrange(year, month)[1])` → `2026-01-31 → 2026-02-28 → 2026-03-31 → 2026-04-30`.
- **Feb 29 annual anchor:** Store `anchor = (2, 29)` and declare the non-leap-year policy explicitly (`clamp_feb_28` vs `roll_mar_01` vs `skip`). Never let `date(year, 2, 29)` throw silently or drift to March 1 accidentally.

## 2. DST Spring-Forward Gaps & Fall-Back Folds (`zoneinfo`)

Given naive local `(year, month, day, hour, minute)` and IANA zone `tz = ZoneInfo(zone)`:

1. Build `d0 = dt.replace(tzinfo=tz, fold=0)` and `d1 = dt.replace(tzinfo=tz, fold=1)`.
2. **Nonexistent (spring-forward gap):** `d0.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None) != dt`. Example: `2026-03-08 02:30` in `America/New_York` never existed on the wall clock.
   - Required policy: `shift_forward` (runs at `03:00` EDT or `03:30` EDT — pick one explicitly!), `run_at_boundary` (`03:00`), or `skip`.
3. **Ambiguous (fall-back repeat):** `d0.utcoffset() != d1.utcoffset()`. Example: `2026-11-01 01:30` in `America/New_York` occurs twice (`EDT -04:00` with `fold=0`, `EST -05:00` with `fold=1`).
   - Required policy: `first_occurrence` (`fold=0`), `second_occurrence` (`fold=1`), or `both` (explicitly rare — never double-charge a billing job!).

## 3. RFC 5545 `RRULE` & Cross-Platform `tzdata` Gotchas

- **Wall-time vs instant:** Store future recurring events as `(local_wall_time, IANA_zone, policy)`, NOT precomputed UTC instants (political DST rule changes shift future UTC offsets!). Store **past** events as UTC instants.
- **Business-day roll conventions:** `Following` (next business day), `Modified Following` (next business day unless it crosses into next month, else previous business day), `Preceding`.
- **Windows / minimal containers:** Python's `zoneinfo` uses OS zoneinfo files. Windows ships none unless `tzdata` is installed — handle `UTC` via `datetime.timezone.utc` and surface `ZoneInfoNotFoundError` loudly instead of falling back to local time.
- **Test across a 4-year horizon** covering at least one leap year (`2028-02-29`), both DST transitions, and year-end rollover (`Dec 31 → Jan 1`).
