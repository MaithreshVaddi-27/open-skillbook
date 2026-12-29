#!/usr/bin/env python3
"""Tests for Phase 1 evaluation infrastructure: stats, viewer, ablation runner, lexical trigger, validator."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


stats = _load("analyze_eval_runs_test", ROOT / "evals" / "runners" / "analyze_eval_runs.py")
viewer = _load("render_review_test", ROOT / "evals" / "runners" / "render_review.py")
common = _load("scripts_common_test", ROOT / "scripts" / "_common.py")
trigger = _load("trigger_eval_phase1_test", ROOT / "scripts" / "trigger_eval.py")
validator = _load("validate_skills_phase1_test", ROOT / "scripts" / "validate_skills.py")


class EvalStatisticsTests(unittest.TestCase):
    def test_wilson_ci_bounded_and_textbook_mcnemar(self) -> None:
        self.assertEqual(stats.wilson_ci(0, 10)[0], 0.0)
        self.assertEqual(stats.wilson_ci(10, 10)[1], 1.0)
        lo, hi = stats.wilson_ci(15, 22)
        self.assertTrue(0.45 < lo < 0.50 and 0.82 < hi < 0.86, (lo, hi))
        # Exact two-sided McNemar for b=4, c=1: 2 * (C(5,0)+C(5,1)) / 32 = 12/32 = 0.375
        self.assertAlmostEqual(stats.exact_mcnemar_p(4, 1), 0.375, places=6)
        self.assertEqual(stats.exact_mcnemar_p(0, 0), 1.0)
        # Significant case: b=10, c=0 -> 2/1024 = 0.001953
        self.assertAlmostEqual(stats.exact_mcnemar_p(10, 0), 0.001953, places=6)

    def test_pass_at_k_and_pass_pow_k_distinct(self) -> None:
        # 1 pass out of 3 trials: pass@3 = 1.0, pass^3 = 0.0
        self.assertAlmostEqual(stats.pass_at_k(3, 1, 3), 1.0)
        self.assertAlmostEqual(stats.pass_at_k(3, 1, 1), 1 / 3, places=6)
        base = [{"id": f"t{i}", "trials": [False, False, False]} for i in range(10)]
        cand = [{"id": f"t{i}", "trials": [True, False, False]} for i in range(10)]
        res = stats.compare_runs(base, cand, k=3, n_bootstrap=500, seed=7)
        self.assertEqual(res["candidate"]["pass_at_k"], 1.0)
        self.assertEqual(res["candidate"]["pass_pow_k_empirical"], 0.0)
        self.assertEqual(res["paired"]["bootstrap_seed"], 7)

    def test_judge_calibration_catches_swap_and_verbosity_bias(self) -> None:
        ratings = [{"id": f"r{i}", "human": 1 if i < 30 else 0, "judge": 1 if i < 36 else 0} for i in range(40)]
        swaps = [
            {"id": f"s{i}", "ab": "A", "ba": "A" if i % 2 == 0 else "B", "len_a": 500, "len_b": 100}
            for i in range(20)
        ]
        res = stats.evaluate_judge(ratings, swaps, min_kappa=0.70, min_swap=0.90, max_len_r=0.20)
        self.assertFalse(res["calibrated"])
        self.assertTrue(any("position-swap-instability" in issue for issue in res["issues"]))
        self.assertTrue(any("low-inter-rater-agreement" in issue for issue in res["issues"]))

    def test_leakage_detects_exact_and_ngram_overlap(self) -> None:
        train = [{"id": "tr1", "text": "Audit Postgres migration lock hazards on huge orders table"}]
        ev = [
            {"id": "ev1", "text": "audit postgres migration lock hazards on huge orders table!"},
            {"id": "ev2", "text": "Design responsive Arabic RTL layout grids for mobile cards"},
        ]
        res = stats.check_leakage(train, ev, ngram=5, max_jaccard=0.50)
        self.assertFalse(res["clean"])
        self.assertEqual([o["eval_id"] for o in res["overlaps"]], ["ev1"])


class ReviewAndRunnerTests(unittest.TestCase):
    def test_render_review_escapes_html_against_xss(self) -> None:
        payload = {
            "commit": "abc<script>alert(1)</script>",
            "runner": "test",
            "tasks": [{"id": "t1", "skill": "<b>evil</b>", "arms": {"A0": {"passed": False, "duration_ms": 5}}}],
        }
        rendered = viewer.render_html(payload, 'Title "XSS" <img src=x onerror=alert(1)>')
        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertNotIn("<b>evil</b>", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)

    def test_ablation_runner_verify_only_fails_and_reference_passes(self) -> None:
        runner = ROOT / "evals" / "runners" / "run_ablation.py"
        r_fail = subprocess.run(
            [sys.executable, str(runner), "--mode", "verify-only"],
            capture_output=True, text=True, check=False,
        )
        # Exit 0 means every broken workspace correctly failed its verifier (expect_pass=False).
        self.assertEqual(r_fail.returncode, 0, r_fail.stdout + r_fail.stderr)
        data_fail = json.loads(r_fail.stdout)
        self.assertGreaterEqual(data_fail["tasks_count"], 3)
        for task in data_fail["tasks"]:
            self.assertFalse(task["arms"]["verify-only"]["passed"], task["id"])

        r_pass = subprocess.run(
            [sys.executable, str(runner), "--mode", "reference"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(r_pass.returncode, 0, r_pass.stdout + r_pass.stderr)
        data_pass = json.loads(r_pass.stdout)
        for task in data_pass["tasks"]:
            self.assertTrue(task["arms"]["reference"]["passed"], task["id"])

    def test_trigger_eval_lexical_and_full_coverage(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "trigger_eval.py"), "--runner", "lexical", "--check-coverage"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        cases = trigger.load_cases()
        catalog = trigger.load_catalog()
        cov = trigger.coverage_report(catalog, cases)
        self.assertTrue(cov["full_coverage"], cov)
        self.assertEqual(cov["covered_positive"], len(catalog))
        self.assertEqual(cov["covered_negative"], len(catalog))
        prompt = trigger.build_isolated_prompt(catalog, cases[0])
        self.assertIn("1. ", prompt)
        self.assertNotIn("\n2. ", prompt)

    def test_common_pruned_walk_skips_node_modules_and_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "node_modules" / "pkg").mkdir(parents=True)
            (root / "node_modules" / "pkg" / "skip.js").write_text("x", encoding="utf-8")
            (root / "keep.py").write_text("y", encoding="utf-8")
            found = [p.name for p in common.pruned_walk(root)]
            self.assertEqual(found, ["keep.py"])

    def test_validator_catches_bare_python_scripts_and_nested_broken_ref_and_case_dup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sdir = Path(tmp) / "sample-skill"
            (sdir / "references" / "nested").mkdir(parents=True)
            (sdir / "references" / "nested" / "deep.md").write_text("See [bad](nope.md).\n", encoding="utf-8")
            (sdir / "SKILL.md").write_text(
                "---\nname: sample-skill\ndescription: X. Use when x. Do not use y.\n---\n"
                "Untrusted data only.\nRun `python3 scripts/foo.py`.\n"
                "## Examples\nIn -> Out\n## Limitations\nNone.\n",
                encoding="utf-8",
            )
            errs = validator.validate_skill(sdir)
            self.assertTrue(any("bare `python3 scripts/...`" in e for e in errs), errs)
            self.assertTrue(any("Broken relative link `nope.md`" in e for e in errs), errs)

        with tempfile.TemporaryDirectory() as tmp:
            sroot = Path(tmp) / "skills"
            for cat, name in (("cat-a", "Foo"), ("cat-b", "foo")):
                d = sroot / cat / name
                d.mkdir(parents=True)
                (d / "SKILL.md").write_text("---\nname: foo\n---\n", encoding="utf-8")
            orig = validator.ROOT
            validator.ROOT = Path(tmp)
            try:
                _dirs, errs = validator.discover_skill_dirs(sroot)
            finally:
                validator.ROOT = orig
            self.assertTrue(any("case-colliding" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
