#!/usr/bin/env python3
"""Tests for Phase 5 Wave 2 P2 skills (#14-#18)."""

from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERMETIC = ROOT / "skills/engineering/build-hermeticity-and-reproducibility-forensics/scripts/diff_build_artifacts.py"
TRACE = ROOT / "skills/backend/distributed-trace-causal-critical-path/scripts/analyze_otel_traces.py"
ABI = ROOT / "skills/engineering/legacy-binary-and-abi-compat-audit/scripts/audit_abi_layout.py"
TEMP = ROOT / "skills/engineering/recurrence-calendar-and-temporal-algebra/scripts/verify_temporal_rules.py"
FIN = ROOT / "skills/backend/financial-model-and-amortization-auditor/scripts/audit_financial_math.py"


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, check=False)


class TestWave2P2Skills(unittest.TestCase):
    def test_build_hermeticity_zip_diff_and_config_scan(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            za = Path(td) / "a.whl"
            zb = Path(td) / "b.whl"
            with zipfile.ZipFile(za, "w") as z:
                zi = zipfile.ZipInfo("a.py", date_time=(2026, 1, 1, 0, 0, 0))
                z.writestr(zi, b"x=1\n")
                zi2 = zipfile.ZipInfo("b.py", date_time=(2026, 1, 1, 0, 0, 0))
                z.writestr(zi2, b"y=2\n")
            with zipfile.ZipFile(zb, "w") as z:
                zi2 = zipfile.ZipInfo("b.py", date_time=(2026, 1, 2, 0, 0, 0))
                z.writestr(zi2, b"y=2\n")
                zi = zipfile.ZipInfo("a.py", date_time=(2026, 1, 1, 0, 0, 0))
                z.writestr(zi, b"x=1\n")
            res = _run([str(HERMETIC), "diff", str(za), str(zb), "--json"])
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("artifact-metadata-drift", rules)
            self.assertIn("archive-entry-order-drift", rules)

            mk = Path(td) / "Makefile"
            mk.write_text("CFLAGS += -march=native -DBUILT=__DATE__\nTZ=America/New_York gzip out.tar\n", encoding="utf-8")
            rc = _run([str(HERMETIC), "scan-config", str(mk), "--json"])
            self.assertEqual(rc.returncode, 1)
            crules = {f["rule"] for f in json.loads(rc.stdout)["findings"]}
            self.assertIn("march-native-flag", crules)
            self.assertIn("build-clock-macro", crules)
            self.assertIn("non-utc-tz-pin", crules)
            self.assertIn("gzip-timestamp-flag", crules)

            # Duplicate ZIP entries must be flagged instead of silently overwritten
            zdup = Path(td) / "dup.zip"
            with zipfile.ZipFile(zdup, "w") as z:
                z.writestr("same.py", b"v1")
                z.writestr("same.py", b"v2")
            rdup = _run([str(HERMETIC), "diff", str(zdup), str(zdup), "--json"])
            self.assertEqual(rdup.returncode, 1)
            self.assertIn("archive-duplicate-entry", {f["rule"] for f in json.loads(rdup.stdout)["findings"]})

    def test_otel_trace_critical_path_skew_and_waterfall(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tr = Path(td) / "trace.json"
            spans = [{"span_id": "r", "parent_id": None, "service": "api", "operation": "checkout", "start_ms": 100, "end_ms": 1000}]
            spans.append({"span_id": "skew", "parent_id": "r", "service": "auth", "operation": "verify", "start_ms": 90, "end_ms": 150})
            for i in range(5):
                spans.append({
                    "span_id": f"inv{i}", "parent_id": "r", "service": "inv", "operation": "get",
                    "start_ms": 200 + i * 50, "end_ms": 240 + i * 50, "status": "ERROR" if i < 3 else "OK",
                })
            tr.write_text(json.dumps({"spans": spans}), encoding="utf-8")
            res = _run([str(TRACE), str(tr), "--json"])
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("clock-skew-detected", rules)
            self.assertIn("n-plus-one-waterfall", rules)
            self.assertIn("retry-storm-detected", rules)

    def test_abi_layout_diff_and_elf64_header(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            v1 = Path(td) / "v1.json"
            v2 = Path(td) / "v2.json"
            v1.write_text(json.dumps({"fields": [{"name": "val", "type": "uint64_t"}, {"name": "cnt", "type": "long"}]}), encoding="utf-8")
            v2.write_text(json.dumps({"fields": [{"name": "flag", "type": "char"}, {"name": "val", "type": "uint64_t"}, {"name": "cnt", "type": "long"}]}), encoding="utf-8")
            res = _run([str(ABI), "diff-struct", str(v1), str(v2), "--model", "lp64", "--json"])
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("abi-non-portable-long", rules)
            self.assertIn("abi-field-offset-shift", rules)
            self.assertIn("abi-struct-size-change", rules)

            elf = Path(td) / "lib.so"
            hdr = b"\x7fELF" + bytes([2, 1]) + b"\x00" * 12 + struct.pack("<H", 0x3E) + b"\x00" * 64
            elf.write_bytes(hdr)
            rb = _run([str(ABI), "inspect-bin", str(elf), "--json"])
            self.assertEqual(rb.returncode, 0, rb.stderr)
            self.assertEqual(json.loads(rb.stdout)["summary"]["format"], "ELF64")

    def test_temporal_drift_dst_and_intervals(self) -> None:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

        has_ny = True
        try:
            ZoneInfo("America/New_York")
        except ZoneInfoNotFoundError:
            has_ny = False

        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "rec.json"
            sp.write_text(json.dumps({
                "timezone": "America/New_York" if has_ny else "UTC", "start_year": 2026, "start_month": 1,
                "anchor_day": 31, "hour": 2, "minute": 30, "months": 4,
                "anchor_mode": "iterative", "check_daily_dst": has_ny,
            }), encoding="utf-8")
            r1 = _run([str(TEMP), "recurrence", str(sp), "--json"])
            self.assertEqual(r1.returncode, 1, r1.stderr)
            trules = {f["rule"] for f in json.loads(r1.stdout)["findings"]}
            self.assertIn("month-end-iterative-drift", trules)
            if has_ny:
                self.assertIn("dst-nonexistent-wall-time", trules)

            iv = Path(td) / "iv.json"
            iv.write_text(json.dumps({"intervals": [
                {"id": "a", "start": "2026-01-01T09:00:00Z", "end": "2026-01-01T10:30:00Z"},
                {"id": "b", "start": "2026-01-01T10:00:00Z", "end": "2026-01-01T11:00:00Z"},
            ]}), encoding="utf-8")
            r2 = _run([str(TEMP), "intervals", str(iv), "--json"])
            self.assertEqual(r2.returncode, 1)
            self.assertIn("interval-overlap", {f["rule"] for f in json.loads(r2.stdout)["findings"]})

    def test_financial_allocation_amortize_daycount_and_xirr(self) -> None:
        r_al = _run([str(FIN), "allocate", "100.00", "3", "--json"])
        self.assertEqual(r_al.returncode, 0, r_al.stderr)
        s_al = json.loads(r_al.stdout)["summary"]
        self.assertEqual(s_al["parts"], ["33.34", "33.33", "33.33"])
        self.assertEqual(s_al["residual"], "0.00")

        # Negative refunds/credit notes must preserve conservation without crashing
        r_neg = _run([str(FIN), "allocate", "-100.00", "3", "--json"])
        self.assertEqual(r_neg.returncode, 0, r_neg.stderr)
        s_neg = json.loads(r_neg.stdout)["summary"]
        self.assertEqual(s_neg["parts"], ["-33.34", "-33.33", "-33.33"])
        self.assertEqual(s_neg["residual"], "0.00")

        r_dc = _run([str(FIN), "day-count", "2026-01-01", "2026-04-01", "ACT/360", "--json"])
        self.assertEqual(r_dc.returncode, 0, r_dc.stderr)
        self.assertEqual(json.loads(r_dc.stdout)["summary"]["year_fraction"], "0.25000000")

        with tempfile.TemporaryDirectory() as td:
            am = Path(td) / "loan.json"
            am.write_text(json.dumps({"principal": "10000.00", "apr": "0.06", "periods": 12}), encoding="utf-8")
            r_am = _run([str(FIN), "amortize", str(am), "--json"])
            self.assertEqual(r_am.returncode, 0, r_am.stderr)
            self.assertEqual(json.loads(r_am.stdout)["summary"]["ending_balance"], "0.00")

            # Row-by-row schedule validation catches balance drift
            bad_sched = Path(td) / "bad_loan.json"
            bad_sched.write_text(json.dumps({
                "principal": "1000.00",
                "apr": "0.12",
                "periods": 1,
                "schedule": [{"payment": "1010.00", "interest": "10.00", "principal": "999.00", "balance": "0.00"}],
            }), encoding="utf-8")
            r_bad = _run([str(FIN), "amortize", str(bad_sched), "--json"])
            self.assertEqual(r_bad.returncode, 1)
            brules = {f["rule"] for f in json.loads(r_bad.stdout)["findings"]}
            self.assertIn("schedule-payment-mismatch", brules)
            self.assertIn("schedule-balance-drift", brules)

            # High annualized XIRR (>1000%) resolved via widened segmented grid
            hi_cf = Path(td) / "hi_cf.json"
            hi_cf.write_text(json.dumps({"cashflows": [
                {"date": "2026-01-01", "amount": -100},
                {"date": "2026-07-02", "amount": 500},
            ]}), encoding="utf-8")
            r_hi = _run([str(FIN), "xirr", str(hi_cf), "--json"])
            self.assertEqual(r_hi.returncode, 0, r_hi.stderr)
            self.assertGreater(json.loads(r_hi.stdout)["summary"]["xirr"], 10.0)

            cf = Path(td) / "cf.json"
            cf.write_text(json.dumps({"cashflows": [
                {"date": "2026-01-01", "amount": -100},
                {"date": "2027-01-01", "amount": 230},
                {"date": "2028-01-01", "amount": -132},
            ]}), encoding="utf-8")
            r_x = _run([str(FIN), "xirr", str(cf), "--json"])
            self.assertEqual(r_x.returncode, 1)
            self.assertIn("multiple-irr-warning", {f["rule"] for f in json.loads(r_x.stdout)["findings"]})


if __name__ == "__main__":
    unittest.main()
