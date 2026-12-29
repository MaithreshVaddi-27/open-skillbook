# Binary Protocol & PCAP Forensics Report

- **Input:** `<path / format>` | **Frames Analyzed:** `<N>` | **Skipped/Truncated:** `<M>`
- **Stream Integrity:** `<CLEAN | TCP_SEQ_GAP_DETECTED | SINGLE_FRAME_ONLY>`

## Recovered Wire Specification

| Offset | Width | Endianness / Encoding | Role | Evidence | Status (`PROVEN` / `HYPOTHESIS` / `AMBIGUOUS`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `0x00` | `2B` | raw bytes | Magic / Sync preamble | constant across `N` frames | `PROVEN` |
| `0x02` | `2B` | `u16le` | Length (`payload only`) | matches `len - k` | `PROVEN` |
| `end-2` | `2B` | `u16le` | `CRC-16/MODBUS` over `[0:-2]` | exact on `N/N` frames | `PROVEN` |

## Findings (`P0`–`P2`)

| Severity | Rule | Location | Message |
| :--- | :--- | :--- | :--- |

## Entropy & Payload Hypotheses

- High-entropy regions (`H > 7.2` bits/byte, `>= 16B`): `<ranges or none>`
- Varint / TLV / timestamp probes: `<decoded values + signedness note>`

## Unverified Scope

- Held-out frame round-trip status: `<VERIFIED / UNVERIFIED>`
- Excluded layers (TLS, VLAN, IPv6 extensions, custom polynomials, MACs): `<list>`
