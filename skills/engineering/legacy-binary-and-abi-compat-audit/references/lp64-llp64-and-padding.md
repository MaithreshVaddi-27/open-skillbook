# LP64 vs LLP64, Struct Padding & ABI Breakage Rules

## 1. Scalar Data Models

| C Type | ILP32 (32-bit) | LP64 (Linux/macOS 64-bit) | LLP64 (Windows 64-bit) |
| :--- | :---: | :---: | :---: |
| `char` / `int8_t` / `uint8_t` | 1 B (align 1) | 1 B (align 1) | 1 B (align 1) |
| `short` / `int16_t` | 2 B (align 2) | 2 B (align 2) | 2 B (align 2) |
| `int` / `int32_t` / `float` | 4 B (align 4) | 4 B (align 4) | 4 B (align 4) |
| **`long` / `unsigned long`** | 4 B (align 4) | **8 B (align 8)** | **4 B (align 4)** |
| `long long` / `int64_t` / `double` | 8 B (align 4/8) | 8 B (align 8) | 8 B (align 8) |
| `size_t` / `void*` | 4 B (align 4) | 8 B (align 8) | 8 B (align 8) |

**Rule:** Never expose `long` or bare `enum` (implementation-defined width/signedness) in cross-platform FFI headers; use fixed-width `int32_t`/`int64_t`/`uint32_t`/`uint64_t`.

## 2. Offset & Tail-Padding Calculation

1. Start `offset = 0`, `max_align = 1`.
2. For each field `(type, size, align)`:
   - Round up: `offset = (offset + align - 1) & ~(align - 1)`.
   - Record field offset; advance `offset += size`; `max_align = max(max_align, align)`.
3. Total struct size = `(offset + max_align - 1) & ~(max_align - 1)` (tail padding ensures arrays keep every element aligned).

## 3. Silent ABI-Breaking Changes (Even When Source Compiles!)

- **Reordering fields or inserting before the end** shifts offsets for all callers compiled against v1 headers.
- **Changing field alignment** (e.g., adding a `uint64_t` to a 4-byte-aligned struct) increases struct size and inserts silent padding holes.
- **Reordering or inserting virtual C++ methods** shifts vtable slot indices without changing symbol names.
- **Passing `#pragma pack(1)` structs across architectures** risks unaligned traps (`SIGBUS`) and diverges from default ABI layout if headers differ on compiler packing flags.
- **Safe evolution:** append-only to opaque/version-tagged structs (`uint32_t cb_size = sizeof(Opts);`) and bump `SONAME` / major version on any incompatible break.
