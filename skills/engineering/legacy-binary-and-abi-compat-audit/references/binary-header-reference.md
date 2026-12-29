# Binary Header Quick Reference

- **ELF (`\x7fELF`):** byte 4 = class (`1`=32-bit, `2`=64-bit), byte 5 = endian (`1`=LE, `2`=BE), `e_machine` at offset 18 (`0x3E`=x86-64, `0xB7`=aarch64).
- **Mach-O:** `0xFEEDFACF` (64-bit LE), `0xCFFAEDFE` (64-bit BE), `0xCAFEBABE` (universal fat binary).
- **PE / COFF:** `MZ` at offset 0, PE offset `u32le` at `0x3C`, `PE\0\0` signature, `Machine` `u16le` (`0x8664`=AMD64, `0xAA64`=ARM64).
