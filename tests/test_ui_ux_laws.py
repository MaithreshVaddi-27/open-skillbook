#!/usr/bin/env python3
"""Automated verification tests for skills/ui-ux-laws."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
SKILL_DIR = SKILLS_DIR / "ui-ux" / "ui-ux-laws"
VALIDATOR = ROOT / "scripts" / "validate_skills.py"

REQUIRED_20_LAWS = [
    "Aesthetic-Usability",
    "Hick's Law",
    "Fitts's Law",
    "Jakob's Law",
    "Miller's Law",
    "Doherty Threshold",
    "Proximity",
    "Similarity",
    "Common Region",
    "Visual Hierarchy",
    "Progressive Disclosure",
    "Recognition Rather Than Recall",
    "Von Restorff Effect",
    "Peak-End Rule",
    "Goal-Gradient Effect",
    "Serial Position Effect",
    "Tesler's Law",
    "Postel's Law",
    "Occam's Razor",
    "Feedback Loops",
]

REQUIRED_SECTIONS_PER_LAW = [
    "**Mechanism:**",
    "**Design Patterns:**",
    "**Anti-Patterns:**",
    "**Applicability & Limitations:**",
    "**Measurable Criteria:**",
]


class UiUxLawsTests(unittest.TestCase):
    def test_validator_passes(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertRegex(res.stdout, r"PASS:\s+(?:ui-ux/)?ui-ux-laws\b")

    def test_skill_md_compact_and_portable(self) -> None:
        skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(skill_text.splitlines()), 200)
        for forbidden in ["AskUserQuestionTool", "/ss-", "~/.claude", "StyleSeed"]:
            self.assertNotIn(forbidden, skill_text)

    def test_all_20_laws_and_engineering_sections_present(self) -> None:
        law_refs = "\n".join(
            (SKILL_DIR / "references" / name).read_text(encoding="utf-8")
            for name in [
                "cognitive-and-decision-laws.md",
                "perceptual-and-gestalt-laws.md",
                "interaction-feedback-and-ergonomics.md",
            ]
        )
        for law in REQUIRED_20_LAWS:
            self.assertIn(law, law_refs, f"Missing UX law: {law}")
        for section in REQUIRED_SECTIONS_PER_LAW:
            self.assertGreaterEqual(law_refs.count(section), 20, f"Missing section coverage for {section}")

    def test_wcag_22_aa_accuracy_present(self) -> None:
        wcag_text = (SKILL_DIR / "references" / "wcag-responsive-and-verification.md").read_text(encoding="utf-8")
        self.assertIn("2.4.11 Focus Not Obscured (Min.)", wcag_text)
        self.assertIn("2.4.13", wcag_text)
        self.assertIn("Level AAA", wcag_text)
        self.assertIn("2.5.8 Target Size (Min.)", wcag_text)
        self.assertIn("24×24", wcag_text)
        self.assertIn("scrollWidth", wcag_text)

    def test_priority_hierarchy_components_and_ethical_guardrails(self) -> None:
        skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("6-Tier Priority Hierarchy", skill_text)
        self.assertIn("component-quick-reference.md", skill_text)
        self.assertIn("Component Quick-Reference", (SKILL_DIR / "references" / "component-quick-reference.md").read_text(encoding="utf-8"))
        all_refs = "\n".join(p.read_text(encoding="utf-8") for p in (SKILL_DIR / "references").glob("*.md"))
        for marker in (
            "URL State & Deep-Linkability",
            "Just-in-Time Permission Requests",
            "Dark Patterns Ban",
            "Thumb Zone",
            "Security & Credential Fields",
            "Escalate Confirmation to the Stakes",
        ):
            self.assertIn(marker, all_refs, f"Missing upgraded UX safeguard: {marker}")


if __name__ == "__main__":
    unittest.main()
