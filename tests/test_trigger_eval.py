#!/usr/bin/env python3
"""Tests for scripts/trigger_eval.py scoring, splitting, parsing (offline)."""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "trigger_eval.py"
SPEC = importlib.util.spec_from_file_location("trigger_eval", SCRIPT)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules["trigger_eval"] = mod
SPEC.loader.exec_module(mod)


def sample_cases() -> list[dict]:
    return [
        {"id": "pos-01", "skill": "a-skill", "should_trigger": True, "should_trigger_skill": None, "query": "q1"},
        {"id": "neg-01", "skill": "a-skill", "should_trigger": False, "should_trigger_skill": "b-skill", "query": "q2"},
        {"id": "neg-02", "skill": "a-skill", "should_trigger": False, "should_trigger_skill": None, "query": "q3"},
    ]


class TriggerEvalTests(unittest.TestCase):
    def test_split_is_deterministic_and_balanced_enough(self) -> None:
        first = [mod.split_of(f"case-{i}") for i in range(50)]
        second = [mod.split_of(f"case-{i}") for i in range(50)]
        self.assertEqual(first, second)
        test_share = first.count("test") / len(first)
        self.assertTrue(0.2 <= test_share <= 0.7, test_share)

    def test_extract_predictions_from_noisy_output(self) -> None:
        cases = sample_cases()
        mod._CASES_CACHE = cases
        text = 'noise [{"qid": 1, "skill": "a-skill"}, {"qid": 2, "skill": null}, {"qid": 3, "skill": "b-skill"}] tail'
        got = mod.extract_predictions(text, cases)
        self.assertEqual(got, {"pos-01": "a-skill", "neg-01": None, "neg-02": "b-skill"})

    def test_score_counts_forbidden_and_wrong_skill(self) -> None:
        cases = sample_cases()
        # force all into whichever split; score both buckets by monkeypatching split
        orig = mod.split_of
        mod.split_of = lambda _id: "test"  # noqa: E731 - test seam
        try:
            trials = [{"pos-01": "a-skill", "neg-01": "a-skill", "neg-02": None}]
            result = mod.score(cases, trials)["test"]
        finally:
            mod.split_of = orig
        self.assertEqual(result["tp"], 1)
        self.assertEqual(result["fp"], 1)          # neg-01 predicted forbidden a-skill
        self.assertEqual(result["fn"], 1)          # neg-01 expected b-skill
        self.assertEqual(result["forbidden_activations"], 1)
        self.assertEqual(result["precision"], 0.5)
        self.assertEqual(result["recall"], 0.5)

    def test_manual_normalization_accepts_both_shapes(self) -> None:
        bare = [[{"id": "pos-01", "predicted": "a-skill"}]]
        wrapped = {"trials": [[{"id": "pos-01", "skill": "a-skill"}]]}
        self.assertEqual(mod.normalize_manual(bare), mod.normalize_manual(wrapped))

    def test_event_texts_and_tokens_extraction(self) -> None:
        raw = "\n".join([
            '{"type":"text","part":{"text":"[{\\"qid\\": 1, \\"skill\\": \\"a-skill\\"}]"}}',
            '{"type":"step_finish","part":{"tokens":{"input":100,"output":20,"reasoning":5,"cache":{"read":900}}}}',
        ])
        text, tokens = mod._event_texts_and_tokens(raw)
        self.assertIn('"qid"', text)
        self.assertEqual(tokens["total"], 125)
        self.assertEqual(tokens["cache_read"], 900)

    def test_score_tie_breaks_to_null_deterministically(self) -> None:
        # A 1-1-1 tie has no majority: prediction must be null regardless of
        # vote order (regression: set-iteration order made ties PYTHONHASHSEED-dependent).
        cases = sample_cases()
        orig = mod.split_of
        mod.split_of = lambda _id: "test"  # noqa: E731 - test seam
        try:
            orders = [
                [{"pos-01": "b-skill", "neg-01": None, "neg-02": "a-skill"},
                 {"pos-01": "a-skill", "neg-01": None, "neg-02": "a-skill"},
                 {"pos-01": None, "neg-01": None, "neg-02": "a-skill"}],
                [{"pos-01": None, "neg-01": None, "neg-02": "a-skill"},
                 {"pos-01": "b-skill", "neg-01": None, "neg-02": "a-skill"},
                 {"pos-01": "a-skill", "neg-01": None, "neg-02": "a-skill"}],
            ]
            for trials in orders:
                per_case = {c["id"]: c for c in mod.score(cases, trials)["test"]["per_case"]}
                self.assertIsNone(per_case["pos-01"]["predicted"])
                # clear majority (a-skill x3) unaffected; unanimous null unaffected
                self.assertEqual(per_case["neg-02"]["predicted"], "a-skill")
                self.assertIsNone(per_case["neg-01"]["predicted"])
        finally:
            mod.split_of = orig

    def test_missing_prediction_does_not_vote_null(self) -> None:
        # A trial omitting a case must not count as a null vote (regression:
        # one prediction + one omission tied and resolved to null).
        cases = sample_cases()
        orig = mod.split_of
        mod.split_of = lambda _id: "test"  # noqa: E731 - test seam
        try:
            trials = [{"pos-01": "a-skill"}, {"neg-01": "b-skill"}]
            per_case = {c["id"]: c for c in mod.score(cases, trials)["test"]["per_case"]}
            self.assertEqual(per_case["pos-01"]["predicted"], "a-skill")
            self.assertEqual(per_case["neg-01"]["predicted"], "b-skill")
            self.assertIsNone(per_case["neg-02"]["predicted"])  # never predicted -> null
        finally:
            mod.split_of = orig

    def test_real_cases_and_catalog_load(self) -> None:
        cases = mod.load_cases()
        catalog = mod.load_catalog()
        on_disk = list((ROOT / "skills").glob("*/*/SKILL.md"))
        self.assertGreaterEqual(len(cases), 40)
        self.assertEqual(len(catalog), len(on_disk))
        names = {name for name, _ in catalog}
        for case in cases:
            self.assertIn(case["skill"], names)
            expected = case.get("should_trigger_skill")
            if expected is not None:
                self.assertIn(expected, names)


if __name__ == "__main__":
    unittest.main()
