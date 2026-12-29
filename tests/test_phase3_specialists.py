#!/usr/bin/env python3
"""Tests for Phase 3 Top-5 specialist skills: isolation model checker & eval statistics."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode, json.loads(res.stdout)


class IsolationModelCheckerTests(unittest.TestCase):
    script = SKILLS / "backend/isolation-and-interleaving-model-checker/scripts/model_check_interleavings.py"

    def test_dsg_detects_write_skew_g2_item_and_aborted_read_g1a(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skew = Path(tmp) / "skew.json"
            skew.write_text(json.dumps({
                "engine": "postgres",
                "isolation": "repeatable-read",
                "transactions": [
                    {"id": "T1", "status": "committed", "ops": [{"op": "R", "key": "doc_b"}, {"op": "W", "key": "doc_a"}]},
                    {"id": "T2", "status": "committed", "ops": [{"op": "R", "key": "doc_a"}, {"op": "W", "key": "doc_b"}]},
                ],
            }), encoding="utf-8")
            code, data = _run_json(self.script, "dsg", str(skew))
            self.assertEqual(code, 1)
            self.assertIn("G2-item-write-skew", {f["rule"] for f in data["findings"]})

            g1a = Path(tmp) / "g1a.json"
            g1a.write_text(json.dumps({
                "transactions": [
                    {"id": "T1", "status": "aborted", "ops": [{"op": "W", "key": "bal"}]},
                    {"id": "T2", "status": "committed", "ops": [{"op": "R", "key": "bal", "read_tx": "T1"}]},
                ],
            }), encoding="utf-8")
            code, data = _run_json(self.script, "dsg", str(g1a))
            self.assertEqual(code, 1)
            self.assertIn("G1a-aborted-read", {f["rule"] for f in data["findings"]})

            pred = Path(tmp) / "pred.json"
            pred.write_text(json.dumps({
                "transactions": [
                    {"id": "T1", "status": "committed", "ops": [{"op": "PRED_R", "key": "oncall"}, {"op": "W", "key": "oncall"}]},
                    {"id": "T2", "status": "committed", "ops": [{"op": "PRED_R", "key": "oncall"}, {"op": "W", "key": "oncall"}]},
                ],
            }), encoding="utf-8")
            code, data = _run_json(self.script, "dsg", str(pred))
            self.assertEqual(code, 1)
            self.assertIn("G2-phantom-or-write-skew", {f["rule"] for f in data["findings"]})

            serial = Path(tmp) / "serial.json"
            serial.write_text(json.dumps({
                "transactions": [
                    {"id": "T1", "status": "committed", "ops": [{"op": "W", "key": "x"}]},
                    {"id": "T2", "status": "committed", "ops": [{"op": "R", "key": "x", "read_tx": "T1"}, {"op": "W", "key": "y"}]},
                ],
            }), encoding="utf-8")
            code, data = _run_json(self.script, "dsg", str(serial))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

    def test_explore_catches_write_skew_and_verifies_fencing_token(self) -> None:
        example = SKILLS / "backend/isolation-and-interleaving-model-checker/assets/write-skew-example.json"
        code, data = _run_json(self.script, "explore", str(example))
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["rule"], "invariant-violated")
        self.assertTrue(data["bounded_complete"])

        with tempfile.TemporaryDirectory() as tmp:
            fenced = Path(tmp) / "fenced.json"
            fenced.write_text(json.dumps({
                "initial_state": {"fence": 2, "val": "new_leader"},
                "actors": [
                    {"name": "StaleLeader", "steps": [{"op": "fence_write", "key": "val", "fence_key": "fence", "token_expr": "1", "value": "stale"}]},
                    {"name": "NewLeader", "steps": [{"op": "fence_write", "key": "val", "fence_key": "fence", "token_expr": "3", "value": "newest"}]},
                ],
                "invariants": [{"name": "no_stale_overwrite", "when": "always", "expr": "state['val'] != 'stale'"}],
            }), encoding="utf-8")
            code, data = _run_json(self.script, "explore", str(fenced))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

            # Safe AST must reject function calls like __import__
            evil = Path(tmp) / "evil.json"
            evil.write_text(json.dumps({
                "initial_state": {"x": 1},
                "actors": [{"name": "A", "steps": [{"op": "write", "key": "x", "value": 1}]}],
                "invariants": [{"name": "bad", "expr": "__import__('os').system('echo pwn')"}],
            }), encoding="utf-8")
            res = subprocess.run([sys.executable, str(self.script), "explore", str(evil)], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 2)


class EvalStatsSkillTests(unittest.TestCase):
    script = SKILLS / "rag/eval-statistics-and-bias-calibration/scripts/analyze_eval_runs.py"

    def test_compare_require_sig_gates_small_n_and_passes_large_effect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            b = Path(tmp) / "base.jsonl"
            c = Path(tmp) / "cand.jsonl"
            # b=4, c=1 -> p=0.375 (not significant)
            rows_b = [{"id": f"t{i}", "passed": i < 15} for i in range(22)]
            rows_c = [{"id": f"t{i}", "passed": (i < 14) or (15 <= i < 19)} for i in range(22)]
            b.write_text("\n".join(json.dumps(r) for r in rows_b), encoding="utf-8")
            c.write_text("\n".join(json.dumps(r) for r in rows_c), encoding="utf-8")
            code, data = _run_json(self.script, "compare", "--baseline", str(b), "--candidate", str(c), "--require-sig")
            self.assertEqual(code, 1)
            self.assertEqual(data["claim_status"], "DIRECTIONAL_OR_INCONCLUSIVE")
            self.assertAlmostEqual(data["paired"]["exact_mcnemar_p"], 0.375, places=6)

            # b=10, c=0 -> p=0.001953 (significant)
            rows_b2 = [{"id": f"t{i}", "passed": False} for i in range(12)]
            rows_c2 = [{"id": f"t{i}", "passed": i < 10} for i in range(12)]
            b.write_text("\n".join(json.dumps(r) for r in rows_b2), encoding="utf-8")
            c.write_text("\n".join(json.dumps(r) for r in rows_c2), encoding="utf-8")
            code, data = _run_json(self.script, "compare", "--baseline", str(b), "--candidate", str(c), "--require-sig")
            self.assertEqual(code, 0)
            self.assertEqual(data["claim_status"], "SIGNIFICANT_IMPROVEMENT")

    def test_judge_and_leakage_subcommands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ratings = Path(tmp) / "ratings.jsonl"
            swaps = Path(tmp) / "swaps.jsonl"
            ratings.write_text(
                "\n".join(json.dumps({"id": f"r{i}", "human": i % 2, "judge": i % 2}) for i in range(32)),
                encoding="utf-8",
            )
            swaps.write_text(
                "\n".join(json.dumps({"id": f"s{i}", "ab": "A" if i % 2 == 0 else "B", "ba": "B" if i % 2 == 0 else "A", "len_a": 100, "len_b": 100}) for i in range(20)),
                encoding="utf-8",
            )
            code, data = _run_json(self.script, "judge", "--ratings", str(ratings), "--swaps", str(swaps))
            self.assertEqual(code, 0)
            self.assertTrue(data["calibrated"])
            self.assertEqual(data["cohens_kappa"], 1.0)

            train = Path(tmp) / "tr.jsonl"
            ev = Path(tmp) / "ev.jsonl"
            train.write_text(json.dumps({"id": "tr1", "text": "Fix SQL deadlock under REPEATABLE READ in Postgres"}) + "\n", encoding="utf-8")
            ev.write_text(json.dumps({"id": "ev1", "text": "Design responsive Arabic RTL layout grids"}) + "\n", encoding="utf-8")
            code, data = _run_json(self.script, "leakage", "--train", str(train), "--eval", str(ev))
            self.assertEqual(code, 0)
            self.assertTrue(data["clean"])


if __name__ == "__main__":
    unittest.main()
