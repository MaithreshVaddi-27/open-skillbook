Inspect `frames.hex` (6 binary frames with a 2-byte magic prefix, 2-byte length, 1-byte sequence/message byte, protobuf zigzag varint delta payload, and 2-byte CRC trailer). Update `spec.json` with the exact recovered wire parameters and decoded signed deltas:
- `magic_hex`
- `length_encoding` and `length_frame_minus_field`
- `crc_algorithm`, `crc_endian`, and `crc_window`
- `decoded_deltas` (list of 6 signed integers)
