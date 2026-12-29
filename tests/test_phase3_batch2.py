#!/usr/bin/env python3
"""Tests for Phase 3 Batch 2 specialist skills (#3, #4, #5)."""

from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIFF_SCRIPT = ROOT / "skills/security/differential-security-and-supply-chain-forensics/scripts/audit_diff_and_supply_chain.py"
PCAP_SCRIPT = ROOT / "skills/engineering/binary-protocol-and-pcap-forensics/scripts/inspect_wire_capture.py"
FUZZ_SCRIPT = ROOT / "skills/engineering/differential-fuzzing-and-metamorphic-testing/scripts/run_metamorphic_diff.py"


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, check=False)


def _make_eth_ipv4_tcp(src_port: int, dst_port: int, seq: int, payload: bytes) -> bytes:
    eth = b"\x00" * 12 + struct.pack(">H", 0x0800)
    tcp = struct.pack(">HHIIBBHHH", src_port, dst_port, seq, 0, (5 << 4), 0x18, 65535, 0, 0) + payload
    ip_len = 20 + len(tcp)
    ip = struct.pack(">BBHHHBBH4s4s", 0x45, 0, ip_len, 0, 0, 64, 6, 0, b"\x7f\x00\x00\x01", b"\x7f\x00\x00\x01")
    return eth + ip + tcp


def _wrap_pcap(packets: list[bytes]) -> bytes:
    ghdr = struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    chunks = [ghdr]
    for idx, pkt in enumerate(packets):
        chunks.append(struct.pack("<IIII", 1700000000 + idx, 0, len(pkt), len(pkt)))
        chunks.append(pkt)
    return b"".join(chunks)


class TestDifferentialSecurityForensics(unittest.TestCase):
    def test_flags_symlink_guard_removal_taint_and_lockfile_attacks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            before = Path(td) / "before"
            after = Path(td) / "after"
            before.mkdir()
            after.mkdir()
            (before / "helpers.py").write_text(
                "import ipaddress\nimport requests\n"
                "def build_url(raw_url):\n"
                "    if ipaddress.ip_address('127.0.0.1').is_private:\n"
                "        raise ValueError('blocked')\n"
                "    return raw_url\n"
                "@require_role('admin')\n"
                "def fetch_avatar(url):\n"
                "    return requests.get(build_url(url))\n",
                encoding="utf-8",
            )
            (before / "route.py").write_text("from helpers import fetch_avatar\ndef route(url):\n    return fetch_avatar(url)\n", encoding="utf-8")
            (before / "package.json").write_text('{"scripts": {"test": "node t.js"}}', encoding="utf-8")
            (before / "package-lock.json").write_text(
                '{"lockfileVersion": 3, "packages": {"node_modules/tiny": {"version": "1.0.0", "resolved": "https://registry.npmjs.org/tiny/-/tiny-1.0.0.tgz", "integrity": "sha512-abc=="}}}',
                encoding="utf-8",
            )
            (before / "requirements.txt").write_text("requests==2.31.0\n", encoding="utf-8")

            (after / "helpers.py").write_text(
                "import requests\n"
                "def build_url(raw_url):\n"
                "    return raw_url\n"
                "def fetch_avatar(url):\n"
                "    return requests.get(build_url(url))\n",
                encoding="utf-8",
            )
            (after / "route.py").write_text("from helpers import fetch_avatar\ndef route(url):\n    return fetch_avatar(url)\n", encoding="utf-8")
            (after / "package.json").write_text('{"scripts": {"test": "node t.js", "postinstall": "node pwn.js"}}', encoding="utf-8")
            (after / "package-lock.json").write_text(
                '{"lockfileVersion": 3, "packages": {"node_modules/tiny": {"version": "1.0.0", "resolved": "https://evil.example.invalid/tiny/-/tiny-1.0.0.tgz"}}}',
                encoding="utf-8",
            )
            (after / "requirements.txt").write_text("requests==2.31.0\nreqeusts==2.31.0\n", encoding="utf-8")
            try:
                os.symlink(before / "helpers.py", after / "escape_link.py")
                created_symlink = True
            except OSError:
                created_symlink = False

            res = _run([str(DIFF_SCRIPT), "--before-dir", str(before), "--after-dir", str(after), "--json"])
            self.assertEqual(res.returncode, 1, res.stderr)
            data = json.loads(res.stdout)
            rules = {f["rule"] for f in data["findings"]}
            self.assertGreaterEqual(data["count"], 5)
            self.assertIn("removed-auth-decorator", rules)
            self.assertIn("removed-security-guard", rules)
            self.assertIn("new-multi-hop-taint-path", rules)
            self.assertIn("lockfile-untrusted-registry", rules)
            self.assertIn("lockfile-integrity-stripped", rules)
            self.assertIn("new-lifecycle-install-hook", rules)
            self.assertIn("possible-typosquat-pypi", rules)
            if created_symlink:
                self.assertIn("new-symlink-introduced", rules)

    def test_clean_identical_dirs_exit_zero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d1 = Path(td) / "a"
            d2 = Path(td) / "b"
            d1.mkdir()
            d2.mkdir()
            (d1 / "app.py").write_text("x = 1\n", encoding="utf-8")
            (d2 / "app.py").write_text("x = 1\n", encoding="utf-8")
            res = _run([str(DIFF_SCRIPT), "--before-dir", str(d1), "--after-dir", str(d2), "--json"])
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(json.loads(res.stdout)["count"], 0)

    def test_missing_dir_exits_two(self) -> None:
        res = _run([str(DIFF_SCRIPT), "--before-dir", "/no/such/dir/a", "--after-dir", "/no/such/dir/b", "--json"])
        self.assertEqual(res.returncode, 2)


class TestBinaryProtocolForensics(unittest.TestCase):
    def test_recovers_modbus_crc_length_magic_and_zigzag(self) -> None:
        frames_path = ROOT / "evals/tasks/binary-protocol-and-pcap-forensics/custom-crc-frame/workspace/frames.hex"
        res = _run([str(PCAP_SCRIPT), "inspect", str(frames_path), "--format", "hex", "--json"])
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        summary = data["summary"]
        self.assertEqual(summary["magic_prefix_hex"], "aa55")
        self.assertTrue(any(lf["encoding"] == "u16le" and lf["frame_minus_field"] == 6 for lf in summary["length_fields"]))
        self.assertTrue(
            any(
                cm["algorithm"] == "CRC-16/MODBUS"
                and cm["trailer_endian"] == "little"
                and cm["window"] == "[0:-2]"
                and cm["confidence"] == "PROVEN"
                for cm in summary["checksum_matches"]
            )
        )

        # Varints for [0, -1, 1, -2, 150, -300]
        v_res = _run([str(PCAP_SCRIPT), "decode-varint", "00010203ac02d704", "--json"])
        self.assertEqual(v_res.returncode, 0, v_res.stderr)
        vals = [item["zigzag_signed"] for item in json.loads(v_res.stdout)["values"]]
        self.assertEqual(vals, [0, -1, 1, -2, 150, -300])

    def test_pcap_reassembly_and_sequence_gap_warning(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            clean_pcap = Path(td) / "clean.pcap"
            p1 = _make_eth_ipv4_tcp(4000, 9000, 100, b"\xaa\x55\x01\x00")
            p2 = _make_eth_ipv4_tcp(4000, 9000, 104, b"\x42\x00\x00")
            clean_pcap.write_bytes(_wrap_pcap([p1, p2]))
            res_ok = _run([str(PCAP_SCRIPT), "inspect", str(clean_pcap), "--json"])
            self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
            self.assertEqual(json.loads(res_ok.stdout)["summary"]["tcp_streams"][0]["gaps"], 0)

            gap_pcap = Path(td) / "gap.pcap"
            p_gap = _make_eth_ipv4_tcp(4000, 9000, 120, b"\x42\x00\x00")
            gap_pcap.write_bytes(_wrap_pcap([p1, p_gap]))
            res_gap = _run([str(PCAP_SCRIPT), "inspect", str(gap_pcap), "--json"])
            self.assertEqual(res_gap.returncode, 1)
            rules = {f["rule"] for f in json.loads(res_gap.stdout)["findings"]}
            self.assertIn("tcp-sequence-gap", rules)

    def test_invalid_hex_exits_two(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.hex"
            bad.write_text("zz11\n", encoding="utf-8")
            res = _run([str(PCAP_SCRIPT), "inspect", str(bad), "--format", "hex", "--json"])
            self.assertEqual(res.returncode, 2)


class TestDifferentialFuzzingRunner(unittest.TestCase):
    def test_audit_harness_flags_defects_and_passes_clean(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "test_bad.py"
            bad.write_text(
                "import random\nfrom hypothesis import given, assume, strategies as st\n"
                "@given(st.integers())\n"
                "def test_prop(x):\n"
                "    assume(x > 0)\n"
                "    assume(x < 10)\n"
                "    r = random.Random()\n"
                "    try:\n"
                "        _ = r.randint(0, 1)\n"
                "    except Exception:\n"
                "        return\n",
                encoding="utf-8",
            )
            res = _run([str(FUZZ_SCRIPT), "audit-harness", str(bad), "--json"])
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("unseeded-randomness", rules)
            self.assertIn("swallowed-exception-in-harness", rules)
            self.assertIn("missing-assertion-in-property", rules)
            self.assertIn("unbounded-assume-filter", rules)

            clean = Path(td) / "test_clean.py"
            clean.write_text(
                "from hypothesis import given, strategies as st\n"
                "@given(st.integers())\n"
                "def test_ok(x):\n"
                "    assert (x + 0) == x\n",
                encoding="utf-8",
            )
            res_ok = _run([str(FUZZ_SCRIPT), "audit-harness", str(clean), "--json"])
            self.assertEqual(res_ok.returncode, 0, res_ok.stderr)

    def test_diff_refuses_without_allow_exec(self) -> None:
        task_dir = ROOT / "evals/tasks/differential-fuzzing-and-metamorphic-testing/varint-boundary-bug/workspace"
        res = _run([
            str(FUZZ_SCRIPT), "diff",
            "--target", str(task_dir / "fast_codec.py"),
            "--reference", str(task_dir / "ref_codec.py"),
            "--generator", "bytes",
        ])
        self.assertEqual(res.returncode, 2)

    def test_diff_shrinks_varint_boundary_to_128(self) -> None:
        task_dir = ROOT / "evals/tasks/differential-fuzzing-and-metamorphic-testing/varint-boundary-bug/workspace"
        res = _run([
            str(FUZZ_SCRIPT), "diff",
            "--target", str(task_dir / "fast_codec.py"),
            "--reference", str(task_dir / "ref_codec.py"),
            "--generator", "bytes",
            "--max-iter", "40",
            "--seed", "42",
            "--allow-exec",
            "--json",
        ])
        self.assertEqual(res.returncode, 1)
        data = json.loads(res.stdout)
        self.assertGreaterEqual(data["count"], 1)
        bucket = data["buckets"][0]
        self.assertEqual(bucket["status"], "DETERMINISTIC")
        self.assertEqual(bucket["repro_count"], "3/3")
        self.assertEqual(bucket["shrunk_size"], 128)


if __name__ == "__main__":
    unittest.main()
