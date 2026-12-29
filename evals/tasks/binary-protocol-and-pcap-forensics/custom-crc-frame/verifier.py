#!/usr/bin/env python3
"""Deterministic verifier for pcap-custom-crc-frame task."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
INSPECTOR = ROOT / "skills/engineering/binary-protocol-and-pcap-forensics/scripts/inspect_wire_capture.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    spec_path = args.workspace / "spec.json"
    frames_path = args.workspace / "frames.hex"
    if not spec_path.is_file() or not frames_path.is_file():
        print(json.dumps({"passed": False, "errors": ["missing spec.json or frames.hex"]}))
        return 1

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    res = subprocess.run(
        [sys.executable, str(INSPECTOR), "inspect", str(frames_path), "--format", "hex", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    errors: list[str] = []
    if res.returncode != 0:
        errors.append(f"inspect_wire_capture.py exited {res.returncode}")
    else:
        summary = json.loads(res.stdout)["summary"]
        if spec.get("magic_hex", "").lower() != summary["magic_prefix_hex"].lower():
            errors.append(f"magic_hex mismatch: got {spec.get('magic_hex')!r}")
        lf_ok = any(
            lf["encoding"] == spec.get("length_encoding") and lf["frame_minus_field"] == spec.get("length_frame_minus_field")
            for lf in summary["length_fields"]
        )
        if not lf_ok:
            errors.append("length_encoding / length_frame_minus_field do not match recovered PROVEN length field")
        crc_ok = any(
            cm["algorithm"] == spec.get("crc_algorithm")
            and cm["trailer_endian"] == spec.get("crc_endian")
            and cm["window"] == spec.get("crc_window")
            and cm["confidence"] == "PROVEN"
            for cm in summary["checksum_matches"]
        )
        if not crc_ok:
            errors.append("CRC parameters do not match PROVEN checksum recovery")

    if spec.get("decoded_deltas") != [0, -1, 1, -2, 150, -300]:
        errors.append(f"decoded_deltas mismatch: got {spec.get('decoded_deltas')!r}")

    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
