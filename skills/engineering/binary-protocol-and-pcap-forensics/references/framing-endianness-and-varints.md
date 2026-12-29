# Framing, Endianness, Bitfields & Varints

## 1. Stream vs Frame Boundaries

TCP is a byte stream, never a message stream. Always check which framing strategy is used:

- **Length-prefixed:** `[magic?][len][payload][crc?]`. Test whether `len` is:
  - *Exclusive* (payload only): `frame_len = header_len + len + trailer_len`
  - *Inclusive of header*: `frame_len = len + trailer_len`
  - *Inclusive of trailer*: `frame_len = header_len + len`
  - *Inclusive of whole frame*: `frame_len = len`
- **Delimiter-framed / byte-stuffed:** e.g., `0x7E` (HDLC), `0xC0` (SLIP), or `0x00` (COBS — Consistent Overhead Byte Stuffing). Look for constant trailing delimiter bytes and escape pairs (`0x7D 0x5E` -> `0x7E`).
- **Fixed-width:** all frames have identical byte length and no varying length field.

## 2. Mixed-Endian Legacy Protocols

Never assume one global endianness for an entire frame:
- Outer transport headers (USB, SMB, x86 firmware logs, MODBUS RTU CRC) are often **little-endian**.
- Inner network/TLV headers (IP/TCP/UDP, TLS, Java/ASN.1, MODBUS RTU data registers) are often **big-endian** (network byte order).
- Test both `<` (LE) and `>` (BE) per field offset independently.

## 3. Protobuf Varints & ZigZag Signed Encoding

Base-128 varint encodes 7 payload bits per byte, LSB group first, with MSB (`0x80`) as continuation bit:
- **Unsigned (`uint32`/`uint64`):** `value |= (byte & 0x7F) << shift`, `shift += 7`. Maximum 10 bytes for 64-bit unsigned.
- **ZigZag (`sint32`/`sint64`):** maps signed integers to small unsigned integers so `-1` takes 1 byte instead of 10:
  - Encode: `(n << 1) ^ (n >> 63)` (for 64-bit) or `2*n` for `n >= 0`, `-2*n - 1` for `n < 0`.
  - Decode: `(u >> 1) ^ -(u & 1)`.
  - Quick spot-check table: `0 -> 0`, `1 -> -1`, `2 -> 1`, `3 -> -2`, `4 -> 2`.
- **Protobuf tag byte:** `field_number = tag >> 3`, `wire_type = tag & 0x07` (`0` varint, `1` 64-bit, `2` length-delimited, `5` 32-bit).

## 4. TLV (Type-Length-Value) Validation

Verify a TLV hypothesis by walking bytes sequentially from the suspected payload offset until exact end-of-frame (before trailer/CRC):
- Zero leftover bytes and zero negative lengths across `>= 2` frames = strong confirmation.
- Check whether `Type` and `Length` are 1B/2B/4B and LE vs BE.

## 5. Bitfield Ordering Traps

- C bitfields are compiler/ABI/endianness-dependent — never define wire specs via raw C bitfields.
- Specify bit offsets explicitly with mask and shift (e.g., `version = (b0 >> 4) & 0x0F`, `ihl = b0 & 0x0F`) and verify LSB-first vs MSB-first bit numbering against a known packet capture.

## 6. Timestamp Probes

Plausible epoch ranges (2015–2035):
- Unix seconds (`u32`/`u64`): `1_420_070_400 .. 2_051_222_400`
- Unix milliseconds (`u64`): `1_420_070_400_000 .. 2_051_222_400_000`
- Unix microseconds (`u64`): `1_420_070_400_000_000 .. 2_051_222_400_000_000`
- Windows FILETIME (`u64`, 100ns ticks since 1601-01-01): add `11_644_473_600` seconds before scaling by `1e7`.
