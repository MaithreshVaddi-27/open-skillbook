#!/usr/bin/env python3
"""audit_abi_layout.py: Pure-stdlib LP64/LLP64 C struct ABI differ & ELF/Mach-O/PE header reader.

Subcommands:
  diff-struct <v1.json> <v2.json> [--model lp64|llp64] [--json]
  inspect-bin <binary> [--json]

Zero third-party imports, zero execution of target binaries, zero network.
Exit codes: 0 clean, 1 P0/P1 ABI breaks, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

TYPE_SIZES: dict[str, dict[str, int]] = {
    "lp64": {
        "char": 1, "int8_t": 1, "uint8_t": 1, "bool": 1,
        "short": 2, "int16_t": 2, "uint16_t": 2,
        "int": 4, "int32_t": 4, "uint32_t": 4, "float": 4,
        "long": 8, "unsigned long": 8,
        "long long": 8, "int64_t": 8, "uint64_t": 8, "double": 8, "size_t": 8, "ptr": 8, "void*": 8,
    },
    "llp64": {
        "char": 1, "int8_t": 1, "uint8_t": 1, "bool": 1,
        "short": 2, "int16_t": 2, "uint16_t": 2,
        "int": 4, "int32_t": 4, "uint32_t": 4, "float": 4,
        "long": 4, "unsigned long": 4,
        "long long": 8, "int64_t": 8, "uint64_t": 8, "double": 8, "size_t": 8, "ptr": 8, "void*": 8,
    },
}


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def compute_layout(fields: list[dict[str, Any]], model: str) -> tuple[list[dict[str, Any]], int, int]:
    table = TYPE_SIZES[model]
    offset = 0
    max_align = 1
    layout: list[dict[str, Any]] = []
    for idx, f in enumerate(fields):
        name = str(f.get("name", f"field_{idx}"))
        ftype = str(f.get("type", "")).strip().lower()
        if ftype.endswith("*"):
            size = table["ptr"]
        elif ftype in table:
            size = table[ftype]
        else:
            raise ValueError(f"Unsupported C type '{ftype}' on field '{name}'")
        align = size
        max_align = max(max_align, align)
        pad = (align - (offset % align)) % align
        offset += pad
        layout.append({"name": name, "type": ftype, "offset": offset, "size": size, "pad_before": pad})
        offset += size
    total_size = offset + ((max_align - (offset % max_align)) % max_align)
    return layout, total_size, max_align


def diff_structs(v1: dict[str, Any], v2: dict[str, Any], model: str) -> tuple[list[Finding], dict[str, Any]]:
    f1 = v1.get("fields")
    f2 = v2.get("fields")
    if not isinstance(f1, list) or not isinstance(f2, list):
        raise ValueError("Struct JSON must contain 'fields' array")
    l1, s1, a1 = compute_layout(f1, model)
    l2, s2, a2 = compute_layout(f2, model)
    findings: list[Finding] = []
    m1 = {x["name"]: x for x in l1}
    m2 = {x["name"]: x for x in l2}

    for item in l2:
        if item["type"] in {"long", "unsigned long"}:
            findings.append(Finding("P1", "abi-non-portable-long", item["name"], f"Field '{item['name']}' uses '{item['type']}' (8B LP64 vs 4B LLP64); prefer int32_t/int64_t."))
    for name, old in m1.items():
        if name not in m2:
            findings.append(Finding("P0", "abi-field-removed", name, f"Field '{name}' (offset {old['offset']}) removed from struct."))
        else:
            new = m2[name]
            if old["offset"] != new["offset"]:
                findings.append(Finding("P0", "abi-field-offset-shift", name, f"Field '{name}' shifted offset {old['offset']} -> {new['offset']}."))
            if old["size"] != new["size"]:
                findings.append(Finding("P0", "abi-field-size-change", name, f"Field '{name}' changed size {old['size']} -> {new['size']} bytes."))
    if s1 != s2:
        findings.append(Finding("P0", "abi-struct-size-change", "struct", f"Total struct size changed {s1} -> {s2} bytes ({model})."))
    if a1 != a2:
        findings.append(Finding("P0", "abi-alignment-change", "struct", f"Struct alignment changed {a1} -> {a2} bytes ({model})."))
    return findings, {"model": model, "v1_size": s1, "v2_size": s2, "v1_layout": l1, "v2_layout": l2}


def inspect_binary_header(path: Path) -> dict[str, Any]:
    data = path.read_bytes()[:256]
    if len(data) >= 20 and data[:4] == b"\x7fELF":
        cls = "ELF64" if data[4] == 2 else "ELF32" if data[4] == 1 else f"ELF?({data[4]})"
        endian = "<" if data[5] == 1 else ">"
        e_machine = struct.unpack_from(endian + "H", data, 18)[0]
        return {"format": cls, "endian": "little" if endian == "<" else "big", "machine": hex(e_machine)}
    if len(data) >= 4 and data[:4] in (b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe"):
        return {"format": "Mach-O", "magic": data[:4].hex()}
    if len(data) >= 0x40 and data[:2] == b"MZ":
        pe_off = struct.unpack_from("<I", data, 0x3C)[0]
        if pe_off + 6 <= len(data) and data[pe_off : pe_off + 4] == b"PE\x00\x00":
            mach = struct.unpack_from("<H", data, pe_off + 4)[0]
            return {"format": "PE", "machine": hex(mach)}
        return {"format": "MZ/PE-unparsed"}
    return {"format": "unknown", "magic": data[:4].hex()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ABI layout differ & binary header inspector.")
    sub = parser.add_subparsers(dest="command", required=True)
    p_ds = sub.add_parser("diff-struct")
    p_ds.add_argument("v1", type=Path)
    p_ds.add_argument("v2", type=Path)
    p_ds.add_argument("--model", choices=("lp64", "llp64"), default="lp64")
    p_ds.add_argument("--json", action="store_true")

    p_bn = sub.add_parser("inspect-bin")
    p_bn.add_argument("binary", type=Path)
    p_bn.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "diff-struct":
            if not args.v1.is_file() or not args.v2.is_file():
                print("Error: v1 and v2 JSON files must exist", file=sys.stderr)
                return 2
            findings, summary = diff_structs(json.loads(args.v1.read_text(encoding="utf-8")), json.loads(args.v2.read_text(encoding="utf-8")), args.model)
        else:
            if not args.binary.is_file() or args.binary.is_symlink():
                print(f"Error: binary not found or symlink: {args.binary}", file=sys.stderr)
                return 2
            summary = inspect_binary_header(args.binary)
            findings = []
    except (ValueError, json.JSONDecodeError, OSError, struct.error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}, indent=2))
    else:
        print(f"ABI Audit ({args.command}): {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
