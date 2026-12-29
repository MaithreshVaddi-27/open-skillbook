#!/usr/bin/env python3
"""inspect_wire_capture.py: Pure-stdlib binary protocol & pcap/pcapng forensic inspector.

Subcommands:
  inspect <input> [--format auto|hex|bin|pcap|pcapng] [--delimiter HEX] [--frame-len N]
                  [--max-bytes 20971520] [--max-frames 10000] [--json]
  decode-varint <hex_csv_or_file> [--offset 0] [--json]

Zero third-party dependencies, zero network access, zero dynamic code execution.
Treats all input files and packet bytes as untrusted data.

Exit codes:
  0: Analysis completed with no P0/P1 findings
  1: P0/P1 findings detected (e.g., TCP sequence gap, truncated/corrupt packet records)
  2: Usage, IO, format, or safety-limit error
"""

from __future__ import annotations

import argparse
import binascii
import json
import math
import struct
import sys
import zlib
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_MAX_BYTES = 20 * 1024 * 1024
DEFAULT_MAX_FRAMES = 10_000


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def _reflect(val: int, width: int) -> int:
    out = 0
    for _ in range(width):
        out = (out << 1) | (val & 1)
        val >>= 1
    return out


def _crc_generic(
    data: bytes,
    width: int,
    poly: int,
    init: int,
    refin: bool,
    refout: bool,
    xorout: int,
) -> int:
    mask = (1 << width) - 1
    top = 1 << (width - 1)
    crc = init & mask
    for b in data:
        cur = _reflect(b, 8) if refin else b
        crc ^= cur << (width - 8)
        for _ in range(8):
            if crc & top:
                crc = ((crc << 1) ^ poly) & mask
            else:
                crc = (crc << 1) & mask
    if refout:
        crc = _reflect(crc, width)
    return (crc ^ xorout) & mask


CRC16_VARIANTS: tuple[tuple[str, int, int, bool, bool, int], ...] = (
    ("CRC-16/CCITT-FALSE", 0x1021, 0xFFFF, False, False, 0x0000),
    ("CRC-16/XMODEM", 0x1021, 0x0000, False, False, 0x0000),
    ("CRC-16/MODBUS", 0x8005, 0xFFFF, True, True, 0x0000),
    ("CRC-16/ARC", 0x8005, 0x0000, True, True, 0x0000),
    ("CRC-16/KERMIT", 0x1021, 0x0000, True, True, 0x0000),
    ("CRC-16/USB", 0x8005, 0xFFFF, True, True, 0xFFFF),
    ("CRC-16/MAXIM", 0x8005, 0x0000, True, True, 0xFFFF),
    ("CRC-16/X25", 0x1021, 0xFFFF, True, True, 0xFFFF),
    ("CRC-16/AUG-CCITT", 0x1021, 0x1D0F, False, False, 0x0000),
    ("CRC-16/GENIBUS", 0x1021, 0xFFFF, False, False, 0xFFFF),
    ("CRC-16/MCRF4XX", 0x1021, 0xFFFF, True, True, 0x0000),
    ("CRC-16/RIELLO", 0x1021, 0xB2AA, True, True, 0x0000),
)

CRC32_VARIANTS: tuple[tuple[str, int, int, bool, bool, int], ...] = (
    ("CRC-32/ISO-HDLC", 0x04C11DB7, 0xFFFFFFFF, True, True, 0xFFFFFFFF),
    ("CRC-32C", 0x1EDC6F41, 0xFFFFFFFF, True, True, 0xFFFFFFFF),
    ("CRC-32/MPEG-2", 0x04C11DB7, 0xFFFFFFFF, False, False, 0x00000000),
    ("CRC-32/BZIP2", 0x04C11DB7, 0xFFFFFFFF, False, False, 0xFFFFFFFF),
)


def _fletcher16(data: bytes) -> int:
    s1 = 0
    s2 = 0
    for b in data:
        s1 = (s1 + b) % 255
        s2 = (s2 + s1) % 255
    return (s2 << 8) | s1


def _shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    length = len(data)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def _clean_hex(text: str) -> bytes:
    cleaned = (
        text.strip()
        .replace(" ", "")
        .replace(":", "")
        .replace("-", "")
        .replace(",", "")
        .replace("_", "")
        .replace("0x", "")
        .replace("0X", "")
    )
    if not cleaned:
        return b""
    if len(cleaned) % 2 != 0:
        raise ValueError(f"Odd-length hex string: {text[:40]!r}")
    return binascii.unhexlify(cleaned)


def _parse_hex_frames(raw: bytes, max_frames: int) -> list[bytes]:
    text = raw.decode("utf-8", errors="strict")
    frames: list[bytes] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            frame = _clean_hex(stripped)
        except (ValueError, binascii.Error) as exc:
            raise ValueError(f"Invalid hex on line {line_no}: {exc}") from exc
        if frame:
            frames.append(frame)
            if len(frames) > max_frames:
                raise ValueError(f"Frame count exceeds limit ({max_frames})")
    return frames


def _extract_ip_payload(
    pkt: bytes,
    linktype: int,
) -> tuple[str, tuple[str, int, str, int], int, bytes] | None:
    ip_offset = -1
    ethertype = 0
    if linktype == 1:  # Ethernet
        if len(pkt) < 14:
            return None
        ethertype = struct.unpack_from(">H", pkt, 12)[0]
        ip_offset = 14
    elif linktype == 101:  # Raw IPv4
        ethertype = 0x0800
        ip_offset = 0
    elif linktype == 113:  # Linux SLL
        if len(pkt) < 16:
            return None
        ethertype = struct.unpack_from(">H", pkt, 14)[0]
        ip_offset = 16
    else:
        return None

    if ethertype != 0x0800 or len(pkt) < ip_offset + 20:
        return None

    ver_ihl = pkt[ip_offset]
    version = ver_ihl >> 4
    ihl = (ver_ihl & 0x0F) * 4
    if version != 4 or ihl < 20 or len(pkt) < ip_offset + ihl:
        return None

    ip_len = struct.unpack_from(">H", pkt, ip_offset + 2)[0]
    proto = pkt[ip_offset + 9]
    src_ip = ".".join(str(b) for b in pkt[ip_offset + 12 : ip_offset + 16])
    dst_ip = ".".join(str(b) for b in pkt[ip_offset + 16 : ip_offset + 20])
    l4_start = ip_offset + ihl
    l4_end = min(len(pkt), ip_offset + ip_len) if ip_len >= ihl else len(pkt)
    if l4_start >= l4_end:
        return None
    l4 = pkt[l4_start:l4_end]

    if proto == 6 and len(l4) >= 20:  # TCP
        src_port, dst_port, seq = struct.unpack_from(">HHI", l4, 0)
        data_off = ((l4[12] >> 4) & 0x0F) * 4
        if data_off < 20 or len(l4) < data_off:
            return None
        payload = l4[data_off:]
        if not payload:
            return None
        return ("tcp", (src_ip, src_port, dst_ip, dst_port), seq, payload)
    if proto == 17 and len(l4) >= 8:  # UDP
        src_port, dst_port, udp_len = struct.unpack_from(">HHH", l4, 0)
        if udp_len < 8:
            return None
        payload = l4[8 : min(len(l4), udp_len)]
        if not payload:
            return None
        return ("udp", (src_ip, src_port, dst_ip, dst_port), 0, payload)
    return None


def _reassemble_streams(
    packets: list[tuple[str, tuple[str, int, str, int], int, bytes]],
    findings: list[Finding],
) -> tuple[list[bytes], list[dict[str, Any]]]:
    tcp_segments: dict[tuple[str, int, str, int], list[tuple[int, bytes]]] = defaultdict(list)
    udp_frames: list[bytes] = []
    stream_summaries: list[dict[str, Any]] = []

    for proto, key, seq, payload in packets:
        if proto == "udp":
            udp_frames.append(payload)
        else:
            tcp_segments[key].append((seq, payload))

    frames: list[bytes] = list(udp_frames)
    for key, segs in sorted(tcp_segments.items()):
        segs.sort(key=lambda item: item[0])
        stream_name = f"{key[0]}:{key[1]}->{key[2]}:{key[3]}"
        expected_seq: int | None = None
        gaps = 0
        retransmits = 0
        buf = bytearray()
        for seq, payload in segs:
            if expected_seq is None:
                buf.extend(payload)
                expected_seq = (seq + len(payload)) & 0xFFFFFFFF
                continue
            delta = (seq - expected_seq) & 0xFFFFFFFF
            if delta == 0:
                buf.extend(payload)
                expected_seq = (expected_seq + len(payload)) & 0xFFFFFFFF
            elif delta < 0x80000000:
                gaps += 1
                findings.append(
                    Finding(
                        severity="P1",
                        rule="tcp-sequence-gap",
                        location=stream_name,
                        message=f"TCP sequence gap of {delta} bytes before seq={seq}; stream reassembly is INCOMPLETE",
                    )
                )
                if buf:
                    frames.append(bytes(buf))
                    buf = bytearray()
                buf.extend(payload)
                expected_seq = (seq + len(payload)) & 0xFFFFFFFF
            else:
                retransmits += 1
                overlap = (expected_seq - seq) & 0xFFFFFFFF
                if len(payload) > overlap:
                    buf.extend(payload[overlap:])
                    expected_seq = (seq + len(payload)) & 0xFFFFFFFF
        if buf:
            frames.append(bytes(buf))
        stream_summaries.append(
            {
                "stream": stream_name,
                "segments": len(segs),
                "gaps": gaps,
                "retransmits": retransmits,
                "reassembled_bytes": sum(len(p) for _, p in segs),
            }
        )
    return frames, stream_summaries


def _parse_pcap(raw: bytes, max_frames: int, findings: list[Finding]) -> tuple[list[bytes], list[dict[str, Any]], int]:
    if len(raw) < 24:
        raise ValueError("Truncated pcap global header (<24 bytes)")
    magic = raw[:4]
    if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"):
        endian = "<"
    elif magic in (b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
        endian = ">"
    else:
        raise ValueError("Unrecognized pcap magic bytes")

    linktype = struct.unpack_from(endian + "I", raw, 20)[0]
    offset = 24
    skipped = 0
    extracted: list[tuple[str, tuple[str, int, str, int], int, bytes]] = []
    record_count = 0

    while offset < len(raw):
        if offset + 16 > len(raw):
            findings.append(
                Finding("P1", "truncated-pcap-record", f"offset:{offset}", "Truncated pcap packet header at EOF")
            )
            skipped += 1
            break
        _, _, incl_len, orig_len = struct.unpack_from(endian + "IIII", raw, offset)
        offset += 16
        if offset + incl_len > len(raw):
            findings.append(
                Finding("P1", "truncated-pcap-payload", f"offset:{offset}", f"Packet incl_len={incl_len} exceeds EOF")
            )
            skipped += 1
            break
        if incl_len < orig_len:
            findings.append(
                Finding("P2", "snaplen-truncation", f"record:{record_count}", f"Packet truncated ({incl_len}/{orig_len} bytes)")
            )
        pkt = raw[offset : offset + incl_len]
        offset += incl_len
        record_count += 1
        if record_count > max_frames:
            raise ValueError(f"PCAP packet count exceeds limit ({max_frames})")
        parsed = _extract_ip_payload(pkt, linktype)
        if parsed is None:
            skipped += 1
        else:
            extracted.append(parsed)

    frames, streams = _reassemble_streams(extracted, findings)
    return frames, streams, skipped


def _parse_pcapng(raw: bytes, max_frames: int, findings: list[Finding]) -> tuple[list[bytes], list[dict[str, Any]], int]:
    if len(raw) < 28 or raw[:4] != b"\x0a\x0d\x0d\x0a":
        raise ValueError("Invalid pcapng SHB header")
    bom = raw[8:12]
    if bom == b"\x4d\x3c\x2b\x1a":
        endian = "<"
    elif bom == b"\x1a\x2b\x3c\x4d":
        endian = ">"
    else:
        raise ValueError("Invalid pcapng byte-order magic")

    offset = 0
    interfaces: list[int] = []
    skipped = 0
    extracted: list[tuple[str, tuple[str, int, str, int], int, bytes]] = []
    record_count = 0

    while offset + 12 <= len(raw):
        block_type, block_len = struct.unpack_from(endian + "II", raw, offset)
        if block_len < 12 or offset + block_len > len(raw):
            findings.append(
                Finding("P1", "truncated-pcapng-block", f"offset:{offset}", f"Invalid pcapng block_len={block_len}")
            )
            skipped += 1
            break
        body = raw[offset + 8 : offset + block_len - 4]
        offset += block_len

        if block_type == 0x0A0D0D0A and len(body) >= 4:  # SHB
            sub_bom = body[:4]
            endian = "<" if sub_bom == b"\x4d\x3c\x2b\x1a" else ">" if sub_bom == b"\x1a\x2b\x3c\x4d" else endian
            interfaces = []
        elif block_type == 0x00000001 and len(body) >= 8:  # IDB
            linktype = struct.unpack_from(endian + "H", body, 0)[0]
            interfaces.append(linktype)
        elif block_type == 0x00000006 and len(body) >= 20:  # EPB
            iface_id, _, _, cap_len, orig_len = struct.unpack_from(endian + "IIIII", body, 0)
            if 20 + cap_len > len(body):
                skipped += 1
                continue
            if cap_len < orig_len:
                findings.append(
                    Finding("P2", "snaplen-truncation", f"record:{record_count}", f"Packet truncated ({cap_len}/{orig_len} bytes)")
                )
            linktype = interfaces[iface_id] if iface_id < len(interfaces) else 1
            pkt = body[20 : 20 + cap_len]
            record_count += 1
            if record_count > max_frames:
                raise ValueError(f"PCAPNG packet count exceeds limit ({max_frames})")
            parsed = _extract_ip_payload(pkt, linktype)
            if parsed is None:
                skipped += 1
            else:
                extracted.append(parsed)

    frames, streams = _reassemble_streams(extracted, findings)
    return frames, streams, skipped


def _detect_format(raw: bytes, requested: str) -> str:
    if requested != "auto":
        return requested
    if len(raw) >= 4 and raw[:4] in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
        return "pcap"
    if len(raw) >= 12 and raw[:4] == b"\x0a\x0d\x0d\x0a":
        return "pcapng"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return "bin"
    non_comment = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if non_comment:
        try:
            for ln in non_comment[:5]:
                _clean_hex(ln)
            return "hex"
        except (ValueError, binascii.Error):
            pass
    return "bin"


def _infer_magic_and_constants(frames: list[bytes]) -> tuple[str, list[int]]:
    if len(frames) < 2:
        return "", []
    min_len = min(len(f) for f in frames)
    prefix = bytearray()
    constants: list[int] = []
    for off in range(min_len):
        vals = {f[off] for f in frames}
        if len(vals) == 1:
            constants.append(off)
            if len(prefix) == off:
                prefix.append(frames[0][off])
    return prefix.hex(), constants


def _infer_length_fields(frames: list[bytes]) -> list[dict[str, Any]]:
    if len(frames) < 2:
        return []
    lengths = [len(f) for f in frames]
    if len(set(lengths)) < 2:
        return []
    min_len = min(lengths)
    specs = [("u8", "B", 1), ("u16le", "<H", 2), ("u16be", ">H", 2), ("u32le", "<I", 4), ("u32be", ">I", 4)]
    matches: list[dict[str, Any]] = []
    for off in range(min(17, min_len)):
        for label, fmt, width in specs:
            if off + width > min_len:
                continue
            deltas = {len(f) - struct.unpack_from(fmt, f, off)[0] for f in frames}
            if len(deltas) == 1:
                delta = next(iter(deltas))
                if -8 <= delta <= 16:
                    matches.append(
                        {
                            "offset": off,
                            "width": width,
                            "encoding": label,
                            "frame_minus_field": delta,
                            "confidence": "PROVEN",
                        }
                    )
    return matches


def _infer_sequence_fields(frames: list[bytes]) -> list[dict[str, Any]]:
    if len(frames) < 3:
        return []
    min_len = min(len(f) for f in frames)
    specs = [("u8", "B", 1), ("u16le", "<H", 2), ("u16be", ">H", 2), ("u32le", "<I", 4), ("u32be", ">I", 4)]
    hits: list[dict[str, Any]] = []
    for off in range(min(17, min_len)):
        for label, fmt, width in specs:
            if off + width > min_len:
                continue
            vals = [struct.unpack_from(fmt, f, off)[0] for f in frames]
            if all(vals[i + 1] - vals[i] == 1 for i in range(len(vals) - 1)):
                hits.append({"offset": off, "width": width, "encoding": label, "first_value": vals[0]})
    return hits


def _find_entropy_regions(frames: list[bytes]) -> list[dict[str, Any]]:
    regions: list[dict[str, Any]] = []
    if not frames:
        return regions
    sample = frames[0]
    if len(sample) < 16:
        return regions
    window = 16
    start: int | None = None
    max_h = 0.0
    for off in range(0, len(sample) - window + 1, 8):
        h = _shannon_entropy(sample[off : off + window])
        if h > 7.2:
            if start is None:
                start = off
            max_h = max(max_h, h)
        elif start is not None:
            regions.append({"start": start, "end": off + 8, "max_entropy": round(max_h, 3)})
            start = None
            max_h = 0.0
    if start is not None:
        regions.append({"start": start, "end": len(sample), "max_entropy": round(max_h, 3)})
    return regions


def _solve_checksums(frames: list[bytes]) -> list[dict[str, Any]]:
    if not frames:
        return []
    min_len = min(len(f) for f in frames)
    confidence = "PROVEN" if len(frames) >= 2 else "HYPOTHESIS"
    matches: list[dict[str, Any]] = []

    def check_algo(name: str, trail_len: int, fmt: str, calc: Any) -> None:
        if min_len <= trail_len + 1:
            return
        max_start = min(8, min_len - trail_len - 1)
        for start_off in range(max_start + 1):
            ok = True
            for frame in frames:
                expected = struct.unpack_from(fmt, frame, len(frame) - trail_len)[0]
                if calc(frame[start_off : len(frame) - trail_len]) != expected:
                    ok = False
                    break
            if ok:
                matches.append(
                    {
                        "algorithm": name,
                        "trailer_bytes": trail_len,
                        "trailer_endian": "little" if fmt.startswith("<") else "big" if fmt.startswith(">") else "byte",
                        "window": f"[{start_off}:-{trail_len}]",
                        "frames_matched": len(frames),
                        "confidence": confidence,
                    }
                )

    check_algo("sum8", 1, "B", lambda d: sum(d) & 0xFF)
    check_algo("sum8-twos-comp", 1, "B", lambda d: (-sum(d)) & 0xFF)
    check_algo("xor8", 1, "B", lambda d: _xor_bytes(d))

    for fmt in ("<H", ">H"):
        check_algo("sum16", 2, fmt, lambda d: sum(d) & 0xFFFF)
        check_algo("Fletcher-16", 2, fmt, _fletcher16)
        for name, poly, init, refin, refout, xorout in CRC16_VARIANTS:
            check_algo(
                name,
                2,
                fmt,
                lambda d, p=poly, i=init, ri=refin, ro=refout, xo=xorout: _crc_generic(d, 16, p, i, ri, ro, xo),
            )

    for fmt in ("<I", ">I"):
        check_algo("Adler-32", 4, fmt, lambda d: zlib.adler32(d) & 0xFFFFFFFF)
        for name, poly, init, refin, refout, xorout in CRC32_VARIANTS:
            if name == "CRC-32/ISO-HDLC":
                check_algo(name, 4, fmt, lambda d: zlib.crc32(d) & 0xFFFFFFFF)
            else:
                check_algo(
                    name,
                    4,
                    fmt,
                    lambda d, p=poly, i=init, ri=refin, ro=refout, xo=xorout: _crc_generic(d, 32, p, i, ri, ro, xo),
                )

    return matches


def _xor_bytes(data: bytes) -> int:
    acc = 0
    for b in data:
        acc ^= b
    return acc


def _cmd_inspect(args: argparse.Namespace) -> int:
    path = Path(args.input)
    if not path.is_file() or path.is_symlink():
        print(f"Error: input file not found or is a symlink: {path}", file=sys.stderr)
        return 2
    size = path.stat().st_size
    if size > args.max_bytes:
        print(f"Error: input size {size} exceeds --max-bytes {args.max_bytes}", file=sys.stderr)
        return 2
    raw = path.read_bytes()
    fmt = _detect_format(raw, args.format)
    findings: list[Finding] = []
    streams: list[dict[str, Any]] = []
    skipped = 0

    try:
        if fmt == "hex":
            frames = _parse_hex_frames(raw, args.max_frames)
        elif fmt == "pcap":
            frames, streams, skipped = _parse_pcap(raw, args.max_frames, findings)
        elif fmt == "pcapng":
            frames, streams, skipped = _parse_pcapng(raw, args.max_frames, findings)
        elif fmt == "bin":
            if args.delimiter:
                delim = _clean_hex(args.delimiter)
                if not delim:
                    raise ValueError("Empty --delimiter")
                frames = [chunk for chunk in raw.split(delim) if chunk]
            elif args.frame_len:
                if args.frame_len <= 0:
                    raise ValueError("--frame-len must be > 0")
                frames = [raw[i : i + args.frame_len] for i in range(0, len(raw), args.frame_len) if raw[i : i + args.frame_len]]
            else:
                frames = [raw] if raw else []
            if len(frames) > args.max_frames:
                raise ValueError(f"Frame count exceeds limit ({args.max_frames})")
        else:
            raise ValueError(f"Unsupported format: {fmt}")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if not frames:
        print("Error: no frames extracted from input", file=sys.stderr)
        return 2

    magic_prefix, const_offsets = _infer_magic_and_constants(frames)
    length_fields = _infer_length_fields(frames)
    seq_fields = _infer_sequence_fields(frames)
    checksums = _solve_checksums(frames)
    entropy_regions = _find_entropy_regions(frames)

    if len(frames) == 1:
        findings.append(
            Finding("P2", "single-frame-ambiguity", str(path), "Only 1 frame available; CRC/length inferences cannot be marked PROVEN")
        )
    if len(checksums) > 1:
        findings.append(
            Finding("P2", "multiple-checksum-matches", str(path), f"{len(checksums)} checksum candidates matched; add varied-length frames to disambiguate")
        )
    if entropy_regions:
        findings.append(
            Finding("P2", "high-entropy-region", str(path), f"Detected {len(entropy_regions)} region(s) with Shannon entropy > 7.2 bits/byte")
        )

    summary = {
        "format": fmt,
        "frame_count": len(frames),
        "frame_lengths": [len(f) for f in frames[:20]],
        "skipped_packets": skipped,
        "magic_prefix_hex": magic_prefix,
        "constant_offsets": const_offsets[:32],
        "length_fields": length_fields,
        "sequence_fields": seq_fields,
        "checksum_matches": checksums,
        "entropy_regions": entropy_regions,
        "tcp_streams": streams,
    }
    payload = {"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"Format: {fmt} | Frames: {len(frames)} | Skipped: {skipped}")
        if magic_prefix:
            print(f"  Magic prefix: 0x{magic_prefix}")
        for lf in length_fields:
            print(f"  Length candidate: off={lf['offset']} {lf['encoding']} frame-field={lf['frame_minus_field']} [{lf['confidence']}]")
        for sf in seq_fields:
            print(f"  Sequence counter: off={sf['offset']} {sf['encoding']} start={sf['first_value']}")
        for cm in checksums:
            print(f"  Checksum match: {cm['algorithm']} ({cm['trailer_endian']}) window={cm['window']} [{cm['confidence']}]")
        for f in findings:
            print(f"  [{f.severity}] {f.rule} ({f.location}): {f.message}")

    has_p0_p1 = any(f.severity in ("P0", "P1") for f in findings)
    return 1 if has_p0_p1 else 0


def _decode_varints(data: bytes, offset: int) -> tuple[list[dict[str, Any]], list[Finding]]:
    values: list[dict[str, Any]] = []
    findings: list[Finding] = []
    idx = offset
    while idx < len(data):
        start = idx
        result = 0
        shift = 0
        terminated = False
        while idx < len(data):
            b = data[idx]
            idx += 1
            result |= (b & 0x7F) << shift
            if not (b & 0x80):
                terminated = True
                break
            shift += 7
            if shift > 63:
                findings.append(
                    Finding("P1", "varint-overflow", f"offset:{start}", "Varint exceeds 10-byte / 64-bit limit")
                )
                terminated = True
                break
        if not terminated:
            findings.append(
                Finding("P1", "truncated-varint", f"offset:{start}", "Varint continuation bit set at EOF")
            )
            break
        zigzag = (result >> 1) ^ -(result & 1)
        values.append(
            {
                "offset": start,
                "byte_len": idx - start,
                "raw_hex": data[start:idx].hex(),
                "unsigned": result,
                "zigzag_signed": zigzag,
            }
        )
    return values, findings


def _cmd_decode_varint(args: argparse.Namespace) -> int:
    src = args.source
    p = Path(src)
    try:
        if p.is_file() and not p.is_symlink():
            if p.stat().st_size > DEFAULT_MAX_BYTES:
                raise ValueError("Input exceeds 20 MiB limit")
            data = p.read_bytes()
        else:
            data = _clean_hex(src)
    except (ValueError, binascii.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.offset < 0 or args.offset >= len(data):
        print(f"Error: --offset {args.offset} out of range for {len(data)} bytes", file=sys.stderr)
        return 2
    values, findings = _decode_varints(data, args.offset)
    payload = {"count": len(findings), "findings": [asdict(f) for f in findings], "values": values}
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        for v in values:
            print(f"off={v['offset']} len={v['byte_len']} raw=0x{v['raw_hex']} unsigned={v['unsigned']} zigzag={v['zigzag_signed']}")
        for f in findings:
            print(f"[{f.severity}] {f.rule} ({f.location}): {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Pure-stdlib binary protocol & pcap/pcapng inspector.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect hex, binary, pcap, or pcapng frames.")
    p_ins.add_argument("input", help="Path to capture or hex/bin frame file.")
    p_ins.add_argument("--format", choices=("auto", "hex", "bin", "pcap", "pcapng"), default="auto")
    p_ins.add_argument("--delimiter", help="Hex delimiter to split raw binary stream.")
    p_ins.add_argument("--frame-len", type=int, help="Fixed frame byte length for raw binary stream.")
    p_ins.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p_ins.add_argument("--max-frames", type=int, default=DEFAULT_MAX_FRAMES)
    p_ins.add_argument("--json", action="store_true")

    p_var = sub.add_parser("decode-varint", help="Decode unsigned and zigzag protobuf varints.")
    p_var.add_argument("source", help="Inline hex bytes or path to binary file.")
    p_var.add_argument("--offset", type=int, default=0)
    p_var.add_argument("--json", action="store_true")

    args = parser.parse_args()
    if args.command == "inspect":
        return _cmd_inspect(args)
    return _cmd_decode_varint(args)


if __name__ == "__main__":
    sys.exit(main())
