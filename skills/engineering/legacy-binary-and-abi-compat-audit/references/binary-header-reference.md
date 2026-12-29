# Binary Header, Symbol Versioning & Dynamic Loader Reference

## 1. Container Header Offsets (Read-Only Triage)

| Format | Magic / Signature | Key Fields | Common Compatibility Traps |
| :--- | :--- | :--- | :--- |
| **ELF (Linux/BSD)** | `\x7fELF` at `0x00` | `e_ident[4]` class (`1`=32-bit, `2`=64-bit), `e_ident[5]` endian (`1`=LE, `2`=BE), `e_machine` u16 at `0x12` (`0x3E`=x86-64, `0xB7`=aarch64) | Missing `SONAME` bump on ABI break; accidental glibc symbol version floor (`GLIBC_2.38`) breaking older Linux distros; `RPATH` vs `RUNPATH` hijacking |
| **Mach-O (macOS/iOS)** | `0xFEEDFACF` (64-bit LE), `0xCFFAEDFE` (64-bit BE), `0xCAFEBABE` (fat/universal) | `cputype` (`0x01000007`=x86_64, `0x0100000C`=arm64), `LC_LOAD_DYLIB` `compatibility_version` / `current_version` | Missing `@rpath`/`@loader_path` install name; arm64 vs x86_64 slice mismatch; unsigned/ad-hoc hardened runtime rejecting third-party dylibs |
| **PE / COFF (Windows)** | `MZ` at `0x00`, `u32le` offset at `0x3C` → `PE\0\0` | `Machine` u16le (`0x8664`=AMD64, `0xAA64`=ARM64), Import/Export Directory tables | CRT heap mismatch (`malloc` in DLL A, `free` in EXE B across `/MD` vs `/MT`); missing `__declspec(dllexport)` or calling-convention mismatch (`__cdecl` vs `__stdcall`) |

## 2. Dynamic Analysis Commands (Optional Tier-2 Accelerators)

When OS binary tools are installed (never required for stdlib `audit_abi_layout.py`):
- **Linux:** `readelf -d -V -Ws libfoo.so`, `nm -D --defined-only libfoo.so`, `abidiff old.so new.so`
- **macOS:** `otool -L -hv libfoo.dylib`, `nm -gU libfoo.dylib`, `lipo -info libfoo.dylib`
- **Windows:** `dumpbin /HEADERS /EXPORTS /IMPORTS foo.dll`

## 3. Public C/FFI Boundary Safety Checklist

- Wrap C++ exports in `extern "C"` with fixed-width `<stdint.h>` types (`int32_t`, `uint64_t`), opaque handle pointers (`typedef struct Foo Foo;`), and explicit `size_t struct_size` version tags at offset 0 for extensible option structs.
- Never pass STL containers (`std::string`, `std::vector`) across shared-library boundaries built with different compilers/runtimes.
- Pair every allocating factory (`foo_create`) with a matching destroyer (`foo_free`) executed inside the same library/allocator.
