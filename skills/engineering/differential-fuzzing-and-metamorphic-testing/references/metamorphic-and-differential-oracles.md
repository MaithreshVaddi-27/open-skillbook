# Metamorphic & Differential Oracles

## 1. Choosing the Strongest Oracle

When no specification oracle exists for every input `x`:
1. **Round-trip / inverse:** `decode(encode(x)) == x` (serializers, compressors, query builders, AST pretty-printers).
2. **Differential:** `fast(x) == ref(x)` or `v2(x) == v1(x)` or `rust_port(x) == python_ref(x)`.
3. **Metamorphic relation `R(f(x), f(T(x)))`:** transform the input in a way whose effect on output is known even without knowing `f(x)`:
   - **Permutation invariance:** shuffling unordered inputs preserves output (`sort`, `sum`, set ops, non-positional filters).
   - **Idempotence:** `f(f(x)) == f(x)` (formatters, canonicalizers, deduplicators, migrations).
   - **Independence of irrelevant alternatives (IIA):** adding a strictly irrelevant document/item must not change the relative order of existing items (catches unstable in-place sorts and global-state leakage).
   - **Scaling / monotonicity:** multiplying positive quantities by `k > 0` scales output proportionally (or adding valid constraints never expands feasible solution count).
   - **Equivalence slicing:** `f(a + b)` relates deterministically to `f(a)` and `f(b)` (associative parsers, chunked compressors, streaming reducers).

## 2. Canonicalization Traps

Before comparing `a` and `b`, declare rules for:
- **Floating point:** `NaN != NaN` in IEEE-754 (decide explicitly whether two `NaN`s match). Separate `-0.0` vs `+0.0` when sign matters (`math.copysign`). Use explicit `rel_tol`/`abs_tol` for non-exact FP rewrites — never silent `==`.
- **Unordered sets/dicts:** sort canonical representations before comparing list outputs from unordered backends.
- **Error semantics:** compare `(ok, error_type)` rather than exact formatted error strings that evolve across versions.

## 3. High-Yield Boundary Generators

Always test deterministic edge seeds **before** random payloads:
- **Integers:** `0, 1, -1, 127, 128, 255, 256, 32767, 32768, 65535, 65536, 2^31-1, -2^31, 2^53, 2^63-1`.
- **Floats:** `0.0, -0.0, 1.0, -1.0, 5e-324` (subnormal), `1e-308`, `1e308`, `inf, -inf, nan`.
- **Strings:** empty, single char, quotes/backslashes, `\x00`, combining diacritics (`e\u0301`), RTL override (`\u202e`), emoji/astral planes (`\U0001f680`), lengths `127/128/255/256`.
- **Byte buffers:** lengths `0, 1, 2, 15, 16, 126, 127, 128, 129, 255, 256, 300`; all `0x00`, all `0xFF`, `0x7F`/`0x80` high-bit varint transitions.
