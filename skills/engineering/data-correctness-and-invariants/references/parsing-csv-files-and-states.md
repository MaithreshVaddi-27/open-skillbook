# Encodings, CSV Security, Parsers & State Machines

## 1. Cross-OS File Encoding & Atomic Writes
- **Explicit `encoding="utf-8"` Always:** On Windows, Python `open(path, "r")`, `Path.read_text()`, and `Path.write_text()` default to locale codepage (`cp1252`), throwing `UnicodeDecodeError`/`UnicodeEncodeError` on valid UTF-8 characters (`—`, `€`, emojis). Always pass `encoding="utf-8"` (and `newline=""` for `csv.writer`).
- **Atomic File Writes (No Half-Written JSON/Configs):** Write to a sibling temp file in the same directory, flush, and replace atomically (`os.replace`) so crashes never corrupt existing files.

---

## 2. CSV Formula Injection & Strict Parsing
- **CSV Export Sanitization:** Spreadsheet apps (`Excel`, `Sheets`, `Calc`) evaluate cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r` as formulas/commands. Prefix dangerous untrusted string cells (e.g., single quote `'=CMD...` or strip/reject per export policy) when generating spreadsheets for humans.
- **Boolean & Numeric Parsing Traps:**
  - In Python: `bool("false") == True`! Parse booleans via explicit allowlists (`{"true", "1", "yes"}` vs `{"false", "0", "no"}`).
  - In JS: `parseInt("08px", 10)` vs `Number(" ") === 0`! Validate full string regex + `Number.isFinite(n)` cleanly; reject `NaN` and `Infinity` (which serialize to `null` in JSON!).
- **JS `.sort()` Lexical Default:** Array.prototype.sort converts elements to UTF-16 strings by default (`[10, 2].sort() === [10, 2]`). Always provide an explicit comparator (`(a, b) => a - b`).

---

## 3. Explicit State-Machine Transitions
- Replace scattered boolean flags (`is_paid`, `is_canceled`, `is_refunded` = 8 combinations, half invalid!) with an explicit `state` enum + allowed-transition map:
  - Enforce `UPDATE orders SET status = $next WHERE id = $id AND status = ANY($allowed_prev)` so invalid or concurrent backward transitions (`refunded -> paid`) fail loudly (`0 rows affected`).
