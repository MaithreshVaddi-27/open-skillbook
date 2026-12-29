#!/usr/bin/env python3
"""Automated verification tests for evals benchmark catalog and OSS release hygiene files."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCORE_SCRIPT = ROOT / "evals" / "score_ablation.py"


class EvalsAndReleaseHygieneTests(unittest.TestCase):
    def test_evals_cases_cover_all_skills_cleanly(self) -> None:
        res = subprocess.run(
            [sys.executable, str(SCORE_SCRIPT), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        payload = json.loads(res.stdout)
        self.assertGreaterEqual(payload["valid_cases"], 67)
        self.assertEqual(payload["errors"], [])

    def test_score_ablation_computes_paired_deltas_and_regressions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            base = tpath / "baseline.jsonl"
            skill = tpath / "with_skill.jsonl"
            base.write_text(
                "\n".join(
                    [
                        json.dumps({"id": "ui-ux-01", "passed": False}),
                        json.dumps({"id": "sec-03", "passed": True}),
                        json.dumps({"id": "eng-06", "passed": False}),
                    ]
                ),
                encoding="utf-8",
            )
            skill.write_text(
                "\n".join(
                    [
                        json.dumps({"id": "ui-ux-01", "passed": True}),
                        json.dumps({"id": "sec-03", "passed": True}),
                        json.dumps({"id": "eng-06", "passed": False}),
                    ]
                ),
                encoding="utf-8",
            )
            res = subprocess.run(
                [sys.executable, str(SCORE_SCRIPT), "--baseline", str(base), "--with-skill", str(skill), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
            ab = json.loads(res.stdout)["ablation"]
            self.assertEqual(ab["evaluated_cases"], 3)
            self.assertEqual(ab["baseline_pass"], 1)
            self.assertEqual(ab["with_skill_pass"], 2)
            self.assertEqual(ab["improved_ids"], ["ui-ux-01"])
            self.assertEqual(ab["regressed_ids"], [])

    def test_score_ablation_rejects_invalid_or_unpaired_results(self) -> None:
        first = {"id": "eng-01", "passed": False}
        second = {"id": "eng-02", "passed": True}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "baseline.jsonl"
            skill = Path(tmp) / "skill.jsonl"
            for left, right, message in (
                ([first], [{"id": "eng-01", "passed": "false"}], "JSON boolean"),
                ([first], [{"id": "eng-01"}], "JSON boolean"),
                ([first], [{"id": [], "passed": True}], "case ID"),
                ([first], [{"id": "unknown", "passed": True}], "case ID"),
                ([first], [first, first], "duplicate case ID"),
                ([first, second], [first], "case IDs must match"),
                ([], [], "No paired results"),
            ):
                with self.subTest(left=left, right=right):
                    for path, rows in ((base, left), (skill, right)):
                        path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
                    res = subprocess.run(
                        [sys.executable, str(SCORE_SCRIPT), "--baseline", str(base), "--with-skill", str(skill)],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
                    self.assertIn(message, res.stderr)

    def test_oss_release_files_and_ci_wiring_present(self) -> None:
        self.assertTrue((ROOT / "SECURITY.md").is_file())
        self.assertTrue((ROOT / "CHANGELOG.md").is_file())
        self.assertTrue((ROOT / "evals" / "README.md").is_file())
        ci_text = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("evals/score_ablation.py", ci_text)


if __name__ == "__main__":
    unittest.main()
