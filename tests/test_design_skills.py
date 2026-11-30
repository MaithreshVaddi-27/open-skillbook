#!/usr/bin/env python3
"""Automated verification tests for the 5 universal design skills and check_tokens.py."""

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
SKILLS_DIR = ROOT / "skills"
VALIDATOR = ROOT / "scripts" / "validate_skills.py"
CHECK_TOKENS = SKILLS_DIR / "design-tokens-architect" / "scripts" / "check_tokens.py"

SPEC = importlib.util.spec_from_file_location("check_tokens", CHECK_TOKENS)
assert SPEC and SPEC.loader
tokens_mod = importlib.util.module_from_spec(SPEC)
sys.modules["check_tokens"] = tokens_mod
SPEC.loader.exec_module(tokens_mod)

DESIGN_SKILLS = [
    "design-tokens-architect",
    "ux-writing-and-microcopy",
    "web-data-viz-and-dashboards",
    "responsive-and-i18n-layout",
    "web-motion-engineering",
]


class DesignSkillsSuiteTests(unittest.TestCase):
    def test_validator_passes_all_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        for name in DESIGN_SKILLS:
            self.assertIn(f"PASS: {name}", res.stdout)

    def test_portability_and_line_budget(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in DESIGN_SKILLS:
            text = (SKILLS_DIR / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 160, f"{name} SKILL.md too long")
            self.assertIn("## Examples", text, f"{name} missing ## Examples")
            self.assertIn("## Limitations", text, f"{name} missing ## Limitations")
            for marker in forbidden:
                self.assertNotIn(marker, text, f"{name} contains non-portable marker {marker}")

    def test_contrast_ratio_math_hex_and_oklch(self) -> None:
        self.assertAlmostEqual(tokens_mod.contrast_ratio("#000000", "#ffffff"), 21.0, places=2)
        self.assertGreaterEqual(tokens_mod.contrast_ratio("#767676", "#ffffff"), 4.5)
        self.assertLess(tokens_mod.contrast_ratio("#999999", "#ffffff"), 4.5)
        self.assertGreaterEqual(tokens_mod.contrast_ratio("oklch(0.15 0.01 250)", "oklch(0.99 0 0)"), 12.0)
        self.assertAlmostEqual(tokens_mod.contrast_ratio("hsl(0, 0%, 0%)", "hsl(0 0% 100%)"), 21.0, places=2)
        # Translucent black (#00000080 -> ~50% alpha) over white composites to ~#808080 -> ~4.00:1 (fails 4.5:1)
        ratio_alpha = tokens_mod.contrast_ratio("#00000080", "#ffffff")
        self.assertAlmostEqual(ratio_alpha, 4.00, places=2)
        self.assertGreater(tokens_mod.contrast_ratio("#00000099", "#ffffff"), 4.5)

    def test_dtcg_and_css_cli_verification(self) -> None:
        dtcg = {
            "color": {
                "primitive": {
                    "$type": "color",
                    "light": {"$value": {"colorSpace": "srgb", "components": [0.99, 0.99, 0.99]}},
                    "dark": {"$value": {"colorSpace": "oklch", "components": [0.18, 0.01, 250]}},
                    "muted": {"$value": "#999999"},
                },
                "semantic": {
                    "$type": "color",
                    "bg": {"$value": "{color.primitive.light}"},
                    "fg": {"$value": "{color.primitive.dark}"},
                    "bad": {"$value": "{color.primitive.muted}"},
                },
            }
        }
        pairs_pass = [{"fg": "color.semantic.fg", "bg": "color.semantic.bg", "min_ratio": 4.5}]
        pairs_fail = [{"fg": "color.semantic.bad", "bg": "color.semantic.bg", "min_ratio": 4.5}]

        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            tok_file = tpath / "tokens.json"
            pass_file = tpath / "pairs_pass.json"
            fail_file = tpath / "pairs_fail.json"
            css_file = tpath / "vars.css"
            tok_file.write_text(json.dumps(dtcg), encoding="utf-8")
            pass_file.write_text(json.dumps(pairs_pass), encoding="utf-8")
            fail_file.write_text(json.dumps(pairs_fail), encoding="utf-8")
            css_file.write_text(":root { --bg: #ffffff; --fg: var(--ink, #111111); --ink: hsl(0, 0%, 10%); }", encoding="utf-8")

            ok_res = subprocess.run(
                [sys.executable, str(CHECK_TOKENS), "--file", str(tok_file), "--pairs", str(pass_file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(ok_res.returncode, 0, ok_res.stdout + ok_res.stderr)
            self.assertTrue(json.loads(ok_res.stdout)["contrast_checks"][0]["pass"])

            bad_res = subprocess.run(
                [sys.executable, str(CHECK_TOKENS), "--file", str(tok_file), "--pairs", str(fail_file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(bad_res.returncode, 1)
            self.assertFalse(json.loads(bad_res.stdout)["contrast_checks"][0]["pass"])

            css_res = subprocess.run(
                [sys.executable, str(CHECK_TOKENS), "--css", str(css_file), "--fg", "fg", "--bg", "bg"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(css_res.returncode, 0, css_res.stdout + css_res.stderr)
            css_eq_res = subprocess.run(
                [sys.executable, str(CHECK_TOKENS), "--css", str(css_file), "--fg=--fg", "--bg=--bg"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(css_eq_res.returncode, 0, css_eq_res.stdout + css_eq_res.stderr)

    def test_dtcg_detects_circular_alias(self) -> None:
        bad = {"a": {"$type": "color", "$value": "{b}"}, "b": {"$type": "color", "$value": "{a}"}}
        _, errors = tokens_mod.flatten_dtcg_tokens(bad)
        self.assertTrue(any("Circular alias" in e for e in errors))

    def test_domain_accuracy_markers_across_references(self) -> None:
        writing = (SKILLS_DIR / "ux-writing-and-microcopy" / "references" / "copy-formulas.md").read_text(encoding="utf-8")
        self.assertIn("What -> Why -> How", writing)
        self.assertIn("WCAG 3.3.4", writing)

        viz = (SKILLS_DIR / "web-data-viz-and-dashboards" / "references" / "chart-selection-and-palettes.md").read_text(encoding="utf-8")
        for hex_code in ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#000000"]:
            self.assertIn(hex_code, viz)

        layout = (SKILLS_DIR / "responsive-and-i18n-layout" / "references" / "intrinsic-and-container-layout.md").read_text(encoding="utf-8")
        self.assertIn("@container", layout)
        self.assertIn("1.4.12", layout)

        motion = (SKILLS_DIR / "web-motion-engineering" / "references" / "reduced-motion-and-accessibility.md").read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion: reduce", motion)
        self.assertIn("2.2.2 Pause, Stop, Hide", motion)
        self.assertIn("2.3.1 Three Flashes", motion)


if __name__ == "__main__":
    unittest.main()
