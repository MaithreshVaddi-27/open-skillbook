#!/usr/bin/env python3
"""Tests for remaining Phase 2 & Phase 4 deliverables."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK_EV = ROOT / "skills/engineering/change-verification-gate/scripts/check_verification_evidence.py"
AUDIT_PROJECT = ROOT / "scripts/audit_project.py"
MATRIX_SCRIPT = ROOT / "scripts/render_harness_matrix.py"
CATALOG = ROOT / "catalog.json"


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, check=False)


class TestVerificationEvidenceJson(unittest.TestCase):
    def test_structured_json_pass_with_nonzero_exit_fails_p0(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = Path(td) / "report.json"
            rep.write_text(
                json.dumps({
                    "commit": "abcdef1",
                    "verdict": "PASS",
                    "commands": [{"command": "pytest", "exit_code": 1}],
                    "unverified": [],
                }),
                encoding="utf-8",
            )
            res = _run([str(CHECK_EV), str(rep), "--json"])
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("verdict-contradicts-exit-code", rules)

    def test_structured_json_clean_passes_zero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = Path(td) / "report.json"
            rep.write_text(
                json.dumps({
                    "commit": "0cd79c1",
                    "verdict": "PASS",
                    "commands": [{"command": "python3 scripts/validate_skills.py", "exit_code": 0}],
                    "skipped": 0,
                    "unverified": ["live Claude Code auth smoke"],
                }),
                encoding="utf-8",
            )
            res = _run([str(CHECK_EV), str(rep), "--json"])
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(json.loads(res.stdout)["count"], 0)

    def test_structured_json_skipped_with_pass_flags_p1(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = Path(td) / "report.json"
            rep.write_text(
                json.dumps({
                    "commit": "abcdef1",
                    "verdict": "PASS",
                    "commands": [{"command": "pytest", "exit_code": 0}],
                    "skipped": 2,
                    "unverified": [],
                }),
                encoding="utf-8",
            )
            res = _run([str(CHECK_EV), str(rep), "--json"])
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("pass-with-skipped-checks", rules)


class TestCatalogPacksAndL1Budget(unittest.TestCase):
    def test_catalog_packs_cover_every_skill_exactly_without_orphans(self) -> None:
        cat = json.loads(CATALOG.read_text(encoding="utf-8"))
        all_skills = {p.parent.name for p in (ROOT / "skills").glob("*/*/SKILL.md")}
        packed: set[str] = set()
        for info in cat["packs"].values():
            packed.update(info["skills"])
        self.assertEqual(all_skills - packed, set())
        self.assertEqual(packed - all_skills, set())

    def test_no_rglob_remains_in_skill_scripts(self) -> None:
        offenders = [
            str(p.relative_to(ROOT))
            for p in (ROOT / "skills").glob("*/*/scripts/*.py")
            if "rglob(" in p.read_text(encoding="utf-8")
        ]
        self.assertEqual(offenders, [])


class TestMonorepoPruningPerformance(unittest.TestCase):
    def test_audit_project_skips_10k_node_modules_under_3s(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            nm = root / "node_modules" / "pkg"
            nm.mkdir(parents=True)
            for i in range(100):
                sub = nm / f"d{i}"
                sub.mkdir()
                for j in range(100):
                    (sub / f"f{j}.js").write_text("export const x = 1;\n", encoding="utf-8")
            (root / "app.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")

            t0 = time.monotonic()
            res = _run([str(AUDIT_PROJECT), str(root), "--json"])
            elapsed = time.monotonic() - t0
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertLess(elapsed, 3.0, f"audit_project took {elapsed:.2f}s on 10k node_modules fixture")


class TestHarnessMatrixRenderer(unittest.TestCase):
    def test_audit_tests_mutant_smoke_requires_allow_exec_and_catches_survivor(self) -> None:
        audit_tests = ROOT / "skills/engineering/behavioral-test-and-mutation-audit/scripts/audit_tests.py"
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "calc.py"
            tst = Path(td) / "test_calc.py"
            src.write_text("def is_adult(age):\n    return age >= 18\n", encoding="utf-8")
            tst.write_text(
                "import unittest\nfrom calc import is_adult\n"
                "class T(unittest.TestCase):\n"
                "    def test_weak(self):\n"
                "        self.assertTrue(is_adult(25))\n",
                encoding="utf-8",
            )
            refused = _run([str(audit_tests), str(tst), "--mutant-smoke", "--src", str(src)])
            self.assertEqual(refused.returncode, 2)

            weak = _run([str(audit_tests), str(tst), "--mutant-smoke", "--src", str(src), "--allow-exec", "--json"])
            self.assertEqual(weak.returncode, 1)
            self.assertEqual(json.loads(weak.stdout)["summary"]["survived"], 1)

            tst.write_text(
                "import unittest\nfrom calc import is_adult\n"
                "class T(unittest.TestCase):\n"
                "    def test_boundary(self):\n"
                "        self.assertTrue(is_adult(18))\n"
                "        self.assertFalse(is_adult(17))\n",
                encoding="utf-8",
            )
            strong = _run([str(audit_tests), str(tst), "--mutant-smoke", "--src", str(src), "--allow-exec", "--json"])
            self.assertEqual(strong.returncode, 0, strong.stderr)
            self.assertEqual(json.loads(strong.stdout)["summary"]["killed"], 1)

    def test_rejects_unpinned_live_claim_and_accepts_pinned(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rdir = Path(td)
            (rdir / "harness-fake.json").write_text(
                json.dumps({"harness": "fake", "activated": True}),
                encoding="utf-8",
            )
            bad = _run([str(MATRIX_SCRIPT), "--results-dir", str(rdir), "--check", "--json"])
            self.assertEqual(bad.returncode, 1)

            (rdir / "harness-fake.json").write_text(
                json.dumps({
                    "harness": "opencode",
                    "version": "2.5.1",
                    "commit": "0cd79c1",
                    "timestamp": "2026-12-29T00:00:00Z",
                    "documented": True,
                    "installed": True,
                    "discovered": True,
                    "activated": True,
                    "execution_tested": False,
                    "evidence_summary": "skill tool event recorded in harness_smoke.py",
                }),
                encoding="utf-8",
            )
            ok = _run([str(MATRIX_SCRIPT), "--results-dir", str(rdir), "--check", "--json"])
            self.assertEqual(ok.returncode, 0, ok.stderr)


if __name__ == "__main__":
    unittest.main()
