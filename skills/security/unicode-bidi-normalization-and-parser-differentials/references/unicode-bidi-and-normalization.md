# Unicode Bidi, Zero-Width & Normalization Collisions

## 1. Trojan Source Bidi Controls (`CVE-2021-42574`)
Controls that visually reorder rendered source code while leaving compiler tokens untouched:
- Embedding/Override: `U+202A` (LRE), `U+202B` (RLE), `U+202C` (PDF), `U+202D` (LRO), `U+202E` (RLO)
- Isolates: `U+2066` (LRI), `U+2067` (RLI), `U+2068` (FSI), `U+2069` (PDI)
- Arabic Letter Mark: `U+061C`

## 2. Zero-Width & Invisible Formatting
- `U+200B` (ZWSP), `U+200C` (ZWNJ), `U+200D` (ZWJ), `U+200E` (LRM), `U+200F` (RLM)
- `U+FEFF` (BOM) anywhere after offset `0`.

## 3. Normalization & Case-Fold Collisions
- Fullwidth ASCII `ａｄｍｉｎ` (`U+FF41...`) folds under `NFKC` to `admin`.
- German `ß` (`U+00DF`) folds under `.casefold()` to `ss`.
- Kelvin sign `K` (`U+212A`) folds to `k`.
- **Rule:** Never validate raw text and pass `normalize("NFKC", x).casefold()` to storage or authZ; normalize **once** at entry and enforce exact ASCII allowlists for identifiers/domains/headers.
