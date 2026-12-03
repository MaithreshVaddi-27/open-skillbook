# ReDoS Mechanics, Safe Pattern Design & Linear Engines

## Why Backtracking Engines Hang

Python `re`, JavaScript `RegExp`, Java `java.util.regex` (classic NFA), PCRE, and `.NET` default `Regex` use **backtracking NFA engines**. When a pattern offers multiple ways to partition the same substring before failing at the end of a pattern, failure tries all $O(2^n)$ or $O(n^k)$ combinations.

## Classic ReDoS Shapes & Safe Rewrites

| Vulnerable Shape | Why It Explodes | Safe Replacement |
| :--- | :--- | :--- |
| `^([a-zA-Z0-9._-]+)+$` | Inner `+` and outer `+` split `"aaaa...!"` in $2^{n-1}$ ways | `^[A-Za-z0-9._-]{1,254}$` |
| `(\s*,\s*)*` or `(?:[a-z]+\s*)*` | Optional inner match inside `*` explodes on trailing bad char | `^(?:[a-z]+(?:\s+[a-z]+)*)$` with mutually exclusive separators |
| `(a\|a?)+` or `(\d\|\d+)+` | Overlapping alternation branches inside a quantifier | Simplify to `a+` or `\d+` (disjoint alternatives only) |
| `^.*foo.*bar.*$` | Multiple unanchored `.*` scans on long non-matching line cause $O(n^3)$ | Require non-overlapping delimiters (`^[^f]*foo[^b]*bar` or `.find()`) + `len <= MAX_LEN` |
| Complex RFC email/HTML/URL regex | Nested quotes/comments/escapes create pathological edge cases | Pre-check length -> `urllib.parse` / HTML parser / `partition('@')` |

## Practical Hardening Rules

1. **Enforce an input ceiling before matching:** Even a safe $O(n^2)$ pattern becomes harmless under `MAX_REGEX_INPUT_BYTES = 4096` (or field max length).
2. **Require disjoint alternatives:** Inside `(A|B)+`, no single character should be able to start both `A` and `B`, and neither branch should match empty string `""`.
3. **Anchor explicitly & avoid leading/trailing `.*`:** Use `^...$` or `\A...\Z` (`re.fullmatch`) when validating whole strings.
4. **Use linear-time engines where untrusted patterns or large texts are unavoidable:**
   - **Python:** `google-re2` (RE2 guarantees $O(n)$ linear time; disallows backreferences/lookahead).
   - **Rust:** `regex` crate (DFA/NFA hybrid, $O(m \cdot n)$ worst case).
   - **Go:** `regexp` stdlib (RE2-based, linear time).
   - **Node.js / JS:** RE2 (`re2` package) for untrusted patterns/texts, or `RegExp` only with static audited patterns + short max-length guards.
   - **.NET:** Pass `RegexOptions.NonBacktracking` (or explicit timeout `TimeSpan.FromMilliseconds(50)`).

## Escaping Untrusted User Queries

Never interpolate raw user text into regex constructors:
- **Python:** `re.escape(user_query)` (or better: `user_query.casefold() in text.casefold()`).
- **JavaScript / TypeScript:**
  ```ts
  const escaped = query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  ```
  Even better for substring search: avoid `RegExp` altogether unless wildcards are explicitly parsed into plain segments.
