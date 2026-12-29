# CRC-16/32 & Checksum Parameter Catalog

All CRC models follow the Rocksoft parametric model: `(width, poly, init, refin, refout, xorout, check)` where `check` is the result on ASCII `b"123456789"`.

## 1. Standard CRC-16 Variants (12)

| Name | Poly | Init | RefIn | RefOut | XorOut | Check (`"123456789"`) | Common Protocols |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `CRC-16/CCITT-FALSE` | `0x1021` | `0xFFFF` | `False` | `False` | `0x0000` | `0x29B1` | Legacy telemetry, Autosar |
| `CRC-16/XMODEM` | `0x1021` | `0x0000` | `False` | `False` | `0x0000` | `0x31C3` | XMODEM, ACARS, LTE |
| `CRC-16/MODBUS` | `0x8005` | `0xFFFF` | `True` | `True` | `0x0000` | `0x4B37` | MODBUS RTU (stored LE!) |
| `CRC-16/ARC` | `0x8005` | `0x0000` | `True` | `True` | `0x0000` | `0xBB3D` | LHA, Bisync |
| `CRC-16/KERMIT` | `0x1021` | `0x0000` | `True` | `True` | `0x0000` | `0x2189` | Kermit, Bluetooth |
| `CRC-16/USB` | `0x8005` | `0xFFFF` | `True` | `True` | `0xFFFF` | `0xB4C8` | USB token/data |
| `CRC-16/MAXIM` | `0x8005` | `0x0000` | `True` | `True` | `0xFFFF` | `0x44C2` | 1-Wire DOW |
| `CRC-16/X25` | `0x1021` | `0xFFFF` | `True` | `True` | `0xFFFF` | `0x906E` | X.25, HDLC, PPP |
| `CRC-16/AUG-CCITT` | `0x1021` | `0x1D0F` | `False` | `False` | `0x0000` | `0xE5CC` | SPI/serial frames |
| `CRC-16/GENIBUS` | `0x1021` | `0xFFFF` | `False` | `False` | `0xFFFF` | `0xD64E` | DARC, EPC |
| `CRC-16/MCRF4XX` | `0x1021` | `0xFFFF` | `True` | `True` | `0x0000` | `0x6F91` | RFID / NFC |
| `CRC-16/RIELLO` | `0x1021` | `0xB2AA` | `True` | `True` | `0x0000` | `0x63D0` | Industrial burners |

## 2. Standard CRC-32 Variants (4)

| Name | Poly | Init | RefIn | RefOut | XorOut | Check (`"123456789"`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `CRC-32/ISO-HDLC` | `0x04C11DB7` | `0xFFFFFFFF` | `True` | `True` | `0xFFFFFFFF` | `0xCBF43926` |
| `CRC-32C` (Castagnoli) | `0x1EDC6F41` | `0xFFFFFFFF` | `True` | `True` | `0xFFFFFFFF` | `0xE3069283` |
| `CRC-32/MPEG-2` | `0x04C11DB7` | `0xFFFFFFFF` | `False` | `False` | `0x00000000` | `0x0376E6E7` |
| `CRC-32/BZIP2` | `0x04C11DB7` | `0xFFFFFFFF` | `False` | `False` | `0xFFFFFFFF` | `0xFC891918` |

## 3. Non-CRC Checksums

- **`sum8`:** `sum(data) & 0xFF` (note: two's-complement variant is `(-sum(data)) & 0xFF`).
- **`xor8`:** bitwise XOR of all bytes (common in NMEA-0183 and simple serial framing).
- **`sum16`:** `sum(data) & 0xFFFF`, tested as LE and BE.
- **`Fletcher-16`:** `s1 = (s1 + b) % 255`, `s2 = (s2 + s1) % 255`, output `(s2 << 8) | s1`.
- **`Adler-32`:** `s1 = (1 + sum) % 65521`, `s2 = (s2 + s1) % 65521`, output `(s2 << 16) | s1` (zlib).

## 4. Window & Collision Traps

- Check whether the preamble/sync bytes (`0xAA 0x55`) are **inside** or **excluded from** the CRC window — off-by-1 or off-by-2 start offsets are the #1 failure mode.
- Always test both trailer byte orders (`<H`/`>H`, `<I`/`>I`).
- With 1 frame, a 1-byte checksum matches 1/256 by chance and 16-bit sweeps across ~20 windows match ~0.05% by coincidence — require `>= 2` frames (and note `AMBIGUOUS` if >1 candidate matches).
