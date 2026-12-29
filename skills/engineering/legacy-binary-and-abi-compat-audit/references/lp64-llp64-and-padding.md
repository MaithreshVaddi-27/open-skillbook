# LP64 vs LLP64 & Struct Alignment Rules

| Type | LP64 (Linux/macOS 64-bit) | LLP64 (Windows 64-bit) |
| :--- | :---: | :---: |
| `char` / `int8_t` / `uint8_t` | 1 B (align 1) | 1 B (align 1) |
| `short` / `int16_t` | 2 B (align 2) | 2 B (align 2) |
| `int` / `int32_t` / `float` | 4 B (align 4) | 4 B (align 4) |
| **`long` / `unsigned long`** | **8 B (align 8)** | **4 B (align 4)** |
| `long long` / `int64_t` / `double` / `void*` | 8 B (align 8) | 8 B (align 8) |

Always round each field's offset up to its alignment, and round final struct size up to `max(field alignments)`. Avoid `long` in public cross-platform FFI headers.
