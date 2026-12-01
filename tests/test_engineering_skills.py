#!/usr/bin/env python3
"""Automated verification tests for zero-slop, api-contract-and-security-audit,
change-verification-gate, and root-cause-debugger.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
SKILL_PATHS = {p.parent.name: p.parent for p in SKILLS_DIR.rglob("SKILL.md")}
VALIDATOR = ROOT / "scripts" / "validate_skills.py"
CRAFT_CHECKER = SKILL_PATHS["zero-slop"] / "scripts" / "check_craft.py"

NEW_SKILLS = [
    "using-skillbook",
    "zero-slop",
    "api-contract-and-security-audit",
    "change-verification-gate",
    "root-cause-debugger",
]


class EngineeringSkillsSuiteTests(unittest.TestCase):
    def test_validator_passes_all_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        for name in NEW_SKILLS:
            self.assertRegex(res.stdout, rf"PASS:\s+(?:[a-z-]+/)?{name}\b")

    def test_portability_examples_limitations_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in NEW_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 160, f"{name} SKILL.md exceeds compact line target")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_check_craft_prose_fences_and_code_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            (tpath / "README.md").write_text(
                "# Demo\n\n"
                "In today's rapidly evolving landscape, this tool seamlessly revolutionizes tests.\n"
                "In conclusion, it is clear this helps teams.\n\n"
                "```markdown\n"
                "In today's rapidly evolving landscape inside code fence must be ignored.\n"
                "```\n",
                encoding="utf-8",
            )
            (tpath / "app.py").write_text(
                "# Initialize counter\n"
                "def run():\n"
                "    try:\n"
                "        return 1\n"
                "    except Exception: pass\n",
                encoding="utf-8",
            )
            (tpath / "lib.rs").write_text(
                "fn calc() { todo!(); dbg!(42); }\n",
                encoding="utf-8",
            )
            res = subprocess.run(
                [sys.executable, str(CRAFT_CHECKER), str(tpath), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 1)
            findings = json.loads(res.stdout)["findings"]
            rules = {f["rule"] for f in findings}
            self.assertIn("staged-opener", rules)
            self.assertIn("ai-hype-vocab", rules)
            self.assertIn("performative-closer", rules)
            self.assertIn("swallowed-exception", rules)
            self.assertIn("unfinished-stub", rules)
            self.assertIn("debug-leftover", rules)
            self.assertIn("narrator-comment", rules)
            # Ensure fenced block line 7 was NOT flagged as prose slop
            self.assertFalse(any(f["location"] == "README.md:7" for f in findings))

    def test_check_craft_clean_repo_returns_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            (tpath / "README.md").write_text("# Tool\n\nValidates JSON schemas in CI.\n", encoding="utf-8")
            (tpath / "main.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(CRAFT_CHECKER), str(tpath), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(json.loads(res.stdout)["count"], 0)

    def test_problem_details_asset_is_valid_rfc9457(self) -> None:
        asset = SKILL_PATHS["api-contract-and-security-audit"] / "assets" / "problem-details.example.json"
        data = json.loads(asset.read_text(encoding="utf-8"))
        for key in ("type", "title", "status", "detail", "errors"):
            self.assertIn(key, data)

    def test_using_skillbook_routes_every_domain_skill(self) -> None:
        router = (SKILL_PATHS["using-skillbook"] / "SKILL.md").read_text(encoding="utf-8")
        for skill_name in SKILL_PATHS:
            if skill_name != "using-skillbook":
                self.assertIn(skill_name, router, f"Router missing skill: {skill_name}")


if __name__ == "__main__":
    unittest.main()
