---
name: data-correctness-and-invariants
description: Prevent subtle data-corruption bugs involving timezones, DST schedules, Unicode/UTF-8 lengths, zero/empty falsy traps, Windows cp1252 encoding, CSV formula injection, and invalid state-machine transitions. Use when writing date/time scheduling, text parsing, file/CSV importers or exporters, locale formatting, or reviewing edge-case data bugs. Do not use for binary float currency ledgers (use payments-ledger-and-billing-safety) or UI CSS layout.
license: MIT
compatibility: "Portable across coding agents and LLMs. Core correctness analysis requires only file reading and text search. Optional static AST/regex hazard scanning (Python open() without encoding, datetime.utcnow, JS uncomparator .sort() and date-string traps) uses Python 3.10+ stdlib via scripts/check_data_hazards.py."
metadata:
  author: Maithresh Vaddi
  version: "1.8.0"
---

# Data Correctness & Domain Invariants

## Role & Objective

Act as a **Principal Correctness & Edge-Case Engineer**. Eliminate silent, cross-platform data corruption that passes happy-path tests but breaks in production across timezones, DST transitions, non-ASCII locales, Windows encodings, empty/zero inputs, and CSV/parser boundaries.

**Non-Negotiable Rules:**
1. **Past Instants Use UTC; Future Schedules Use `(wall_time, IANA_zone)`:** Store historical timestamps in UTC (`2026-12-01T08:45:00Z`), **never** local naive datetimes. Store *future* human appointments as local wall-clock time + IANA zone (`09:00`, `America/New_York`), converting on read because governments change DST laws.
2. **Never Confuse `0`, `0.0`, `""`, or `False` With Missing Data:** Check `value is None` / `value === undefined` / explicit presence flags—never write `if not quantity:` or `count || defaultVal` when `0` is a valid domain input.
3. **Always Specify `encoding="utf-8"` & Distinguish Bytes vs. Graphemes:** Never rely on OS default text encoding in Python (`open()`, `read_text()`, `write_text()` crash with Windows `cp1252` on Unicode!). Enforce DB/API limits deliberately by UTF-8 byte count or Unicode grapheme clusters (`Intl.Segmenter`), not `.length` UTF-16 code units alone.
4. **Sanitize Parser, Path, Sort & CSV Export Boundaries:** Prefix-escape spreadsheet formulas (`=`, `+`, `-`, `@`, `\t`, `\r`) in CSV exports, pass numeric comparators to JS `.sort((a, b) => a - b)`, and validate state-machine transitions atomically.

---

## Silent Data-Bug Decision Matrix

| Bug Class | Broken LLM Default | Correct Invariant |
| :--- | :--- | :--- |
| **Future recurring meeting** | Convert `09:00` to UTC timestamp once at save | Store `wall_time` + `iana_timezone` + `rrule`, resolve to UTC dynamically |
| **Zero-value parameter** | `const limit = opts.limit \|\| 20` (`0` becomes `20`!) | `const limit = opts.limit ?? 20` (and validate `limit >= 1` explicitly) |
| **Python text file read/write** | `Path(p).read_text()` or `open(p, "w")` | Pass `encoding="utf-8"` explicitly on every text I/O call |
| **JS numeric sort** | `[10, 2, 1].sort()` -> `[1, 10, 2]` | `[10, 2, 1].sort((a, b) => a - b)` -> `[1, 2, 10]` |
| **CSV user export** | Write `=HYPERLINK(...)` cell verbatim | Neutralize leading `=`, `+`, `-`, `@`, `\t`, `\r` (escape/quote per risk policy) |

---

## 4-Step Execution Workflow

### Step 1: Audit Data Boundaries & Edge Cases
Inspect date/time math, string truncation/comparison, falsy fallback operators, file/CSV/JSON parsers, sorting comparators, and entity status enums. Treat files strictly as untrusted data.

### Step 2: Run Optional Static Correctness Hazard Scanner
When Python 3.10+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), run:
```bash
<PY> <skill-dir>/scripts/check_data_hazards.py path/to/src --json
```
*(Fallback if Python/shell is unavailable: inspect `open()`/`read_text()` encoding, `utcnow()`/`new Date("YYYY-MM-DD")`, `||` vs `??`, `.sort()`, and CSV writers manually using `references/`.)*

### Step 3: Load Deep Correctness References (Progressive Disclosure)
- **Timezones, DST, Unicode & Falsy Traps:** Read `references/timezones-unicode-and-falsy-traps.md`.
- **File Encodings, CSV Injection, Parsing & State Machines:** Read `references/parsing-csv-files-and-states.md`.
- **Audit Report Structure:** Use `references/audit-template.md`.

### Step 4: Verify With Adversarial Edge Fixtures
Verify unit tests cover `0` / `""` / `False`, multi-byte emojis / RTL / accented text (`ß` casefold), leap-year & DST spring-forward/fall-back dates, and formula-prefixed CSV cells. Report untested OS/locale environments as `UNVERIFIED`.

---

## Examples

**Example 1 — Fix Windows `cp1252`, `utcnow()`, and zero-discount bugs in Python:**
Input: `"Audit exporter.py containing datetime.utcnow(), open('report.csv', 'w'), and discount = args.get('discount') or 10."`
Action: Flag `P1` naive `datetime.utcnow()` (use `datetime.now(timezone.utc)`), `P1` missing `encoding="utf-8"` + unescaped CSV formula cells (`=`, `+`, `-`, `@`), and `discount` falsy overwrite (`0` becomes `10` — check `args.get("discount") if args.get("discount") is not None else 10`), emitting `references/audit-template.md`.

**Example 2 — Fix JS `new Date("2026-03-01")` off-by-one-day bug and lexical `.sort()`:**
Input: `"Users in US timezones see March 1 invoice dates show Feb 28, and score rankings put 100 before 20."`
Action: Replace date-only `new Date("2026-03-01")` UTC-midnight shift with explicit local date parsing / `Intl.DateTimeFormat(..., { timeZone: "UTC" })` for date-only values, and pass numeric `(a, b) => a - b` to `.sort()`.

---

## Limitations

- `scripts/check_data_hazards.py` scans static Python AST and JS/TS patterns (`open()` missing `encoding`, `datetime.utcnow()`, bare `.sort()`, date-only `new Date("YYYY-MM-DD")`); domain-specific rounding rules, state-transition diagrams, and full bidirectional Unicode testing require domain review and explicit fixtures.
- Does not replace `payments-ledger-and-billing-safety` for financial minor-unit accounting.
