#!/usr/bin/env python3
"""Automated verification tests for the 6 pure-engineering skills added in v1.3.0."""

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

TIER4_SKILLS = [
    "api-and-schema-evolution",
    "git-archaeology-and-conflict-resolution",
    "env-config-and-monorepo-dx",
    "profiling-and-benchmark-rigor",
    "dependency-and-build-hygiene",
    "technical-review-and-adr-craft",
]


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode, json.loads(res.stdout)


class Tier4EngineeringSkillsTests(unittest.TestCase):
    def test_validator_and_catalog_reach_42_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertGreaterEqual(len(SKILL_PATHS), 42)
        for name in TIER4_SKILLS:
            self.assertIn(name, SKILL_PATHS)
            self.assertRegex(res.stdout, rf"PASS:\s+engineering/{name}\b")

    def test_portability_compactness_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in TIER4_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 160, f"{name} SKILL.md exceeds 160 lines")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_diff_wire_contracts_flags_breaking_and_accepts_additive(self) -> None:
        script = SKILL_PATHS["api-and-schema-evolution"] / "scripts" / "diff_wire_contracts.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            v1 = tpath / "v1.json"
            v2_bad = tpath / "v2_bad.json"
            v2_good = tpath / "v2_good.json"

            v1_doc = {
                "paths": {
                    "/orders": {
                        "post": {
                            "requestBody": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "required": ["amount"],
                                            "properties": {"amount": {"type": "integer"}},
                                        }
                                    }
                                }
                            },
                            "responses": {
                                "200": {
                                    "content": {
                                        "application/json": {
                                            "schema": {
                                                "type": "object",
                                                "properties": {"user_id": {"type": "string"}},
                                            }
                                        }
                                    }
                                }
                            },
                        }
                    }
                }
            }
            v1.write_text(json.dumps(v1_doc), encoding="utf-8")

            v2_bad_doc = {
                "paths": {
                    "/orders": {
                        "post": {
                            "requestBody": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "required": ["amount", "currency"],
                                            "properties": {
                                                "amount": {"type": "string"},
                                                "currency": {"type": "string"},
                                            },
                                        }
                                    }
                                }
                            },
                            "responses": {
                                "200": {
                                    "content": {
                                        "application/json": {
                                            "schema": {
                                                "type": "object",
                                                "properties": {"account_id": {"type": "string"}},
                                            }
                                        }
                                    }
                                }
                            },
                        }
                    }
                }
            }
            v2_bad.write_text(json.dumps(v2_bad_doc), encoding="utf-8")
            code, data = _run_json(script, str(v1), str(v2_bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {"newly-required-field", "schema-type-changed", "property-removed"},
            )

            v2_good_doc = {
                "paths": {
                    "/orders": {
                        "post": {
                            "requestBody": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "required": ["amount"],
                                            "properties": {
                                                "amount": {"type": "integer"},
                                                "currency": {"type": "string"},
                                            },
                                        }
                                    }
                                }
                            },
                            "responses": {
                                "200": {
                                    "content": {
                                        "application/json": {
                                            "schema": {
                                                "type": "object",
                                                "properties": {
                                                    "user_id": {"type": "string"},
                                                    "account_id": {"type": "string"},
                                                },
                                            }
                                        }
                                    }
                                }
                            },
                        }
                    }
                }
            }
            v2_good.write_text(json.dumps(v2_good_doc), encoding="utf-8")
            code_ok, data_ok = _run_json(script, str(v1), str(v2_good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_scan_conflict_markers_flags_markers_and_passes_clean(self) -> None:
        script = SKILL_PATHS["git-archaeology-and-conflict-resolution"] / "scripts" / "scan_conflict_markers.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad"
            bad.mkdir()
            # Construct marker tokens dynamically so this test file never triggers marker scanners.
            m_open = "<" * 7 + " HEAD"
            m_sep = "=" * 7
            m_close = ">" * 7 + " main"
            (bad / "app.py").write_text(f"x = 1\n{m_open}\na = 2\n{m_sep}\na = 3\n{m_close}\n", encoding="utf-8")
            (bad / "app.py.orig").write_text("backup\n", encoding="utf-8")

            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {"unresolved-conflict-marker", "unresolved-conflict-separator", "stray-merge-artifact"},
            )

            good = tpath / "good"
            good.mkdir()
            (good / "app.py").write_text("a = 3\n", encoding="utf-8")
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_check_env_and_cycles_detects_cycles_and_env_drift(self) -> None:
        script = SKILL_PATHS["env-config-and-monorepo-dx"] / "scripts" / "check_env_and_cycles.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_proj"
            bad.mkdir()
            (bad / ".env.example").write_text("DATABASE_URL=postgres://localhost/app\n", encoding="utf-8")
            (bad / "mod_a.py").write_text(
                "import os\nimport mod_b\nKEY = os.getenv('MISSING_API_KEY')\n",
                encoding="utf-8",
            )
            (bad / "mod_b.py").write_text("import mod_a\n", encoding="utf-8")
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {"circular-python-import", "undocumented-env-var"},
            )

            good = tpath / "good_proj"
            good.mkdir()
            (good / ".env.example").write_text("STRIPE_KEY=placeholder\n", encoding="utf-8")
            (good / "types.py").write_text("class Item: pass\n", encoding="utf-8")
            (good / "mod_a.py").write_text(
                "from typing import TYPE_CHECKING\nimport os\n"
                "if TYPE_CHECKING:\n    import mod_b\n"
                "K = os.getenv('STRIPE_KEY')\n",
                encoding="utf-8",
            )
            (good / "mod_b.py").write_text("import mod_a\n", encoding="utf-8")
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_compare_benchmarks_detects_noise_regression_and_real_win(self) -> None:
        script = SKILL_PATHS["profiling-and-benchmark-rigor"] / "scripts" / "compare_benchmarks.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            base = tpath / "base.json"
            slow = tpath / "slow.json"
            fast = tpath / "fast.json"

            base.write_text(json.dumps([100.0 + (i % 3) for i in range(20)]), encoding="utf-8")
            slow.write_text(json.dumps([115.0 + (i % 3) for i in range(20)]), encoding="utf-8")
            fast.write_text(json.dumps([40.0 + (i % 2) for i in range(20)]), encoding="utf-8")

            code_bad, data_bad = _run_json(script, str(base), str(slow))
            self.assertEqual(code_bad, 1)
            self.assertEqual(data_bad["findings"][0]["rule"], "candidate-median-regression")

            code_ok, data_ok = _run_json(script, str(base), str(fast))
            self.assertEqual(code_ok, 0)
            self.assertGreater(data_ok["summary"]["median_speedup_x"], 2.0)

    def test_audit_manifest_deps_flags_floating_and_dev_leaks(self) -> None:
        script = SKILL_PATHS["dependency-and-build-hygiene"] / "scripts" / "audit_manifest_deps.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad"
            bad.mkdir()
            (bad / "package.json").write_text(
                json.dumps(
                    {
                        "dependencies": {"express": "latest", "vitest": "^2.0.0", "zod": "^3.23.0"},
                        "devDependencies": {"zod": "^3.23.0"},
                    }
                ),
                encoding="utf-8",
            )
            (bad / "requirements.txt").write_text("fastapi\npytest==8.0.0\n", encoding="utf-8")
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "floating-dependency-spec",
                    "dev-tool-in-prod-dependencies",
                    "duplicate-prod-and-dev-dependency",
                    "unpinned-requirement",
                },
            )

            good = tpath / "good"
            good.mkdir()
            (good / "package.json").write_text(
                json.dumps(
                    {
                        "dependencies": {"zod": "^3.23.8"},
                        "devDependencies": {"vitest": "^2.1.0"},
                    }
                ),
                encoding="utf-8",
            )
            (good / "requirements.txt").write_text("fastapi==0.115.0\n", encoding="utf-8")
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_adrs_flags_collisions_and_passes_complete_set(self) -> None:
        script = SKILL_PATHS["technical-review-and-adr-craft"] / "scripts" / "audit_adrs.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_adr"
            bad.mkdir()
            (bad / "0001-one.md").write_text(
                "# ADR-0001: Choice\n**Status:** Superseded by ADR-9999\n## Context\nx\n",
                encoding="utf-8",
            )
            (bad / "0001-dup.md").write_text("# ADR-0001: Dup\n", encoding="utf-8")
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertTrue(
                {
                    "duplicate-adr-number",
                    "broken-superseding-adr-ref",
                    "adr-missing-status",
                    "adr-missing-decision",
                    "adr-missing-consequences",
                    "adr-missing-alternatives",
                }.issubset(rules)
            )

            good = tpath / "good_adr"
            good.mkdir()
            (good / "0001-outbox.md").write_text(
                "# ADR-0001: Use Postgres Outbox\n"
                "**Status:** Accepted\n"
                "## Context\nNeed atomic events.\n"
                "## Decision\nUse outbox table.\n"
                "## Alternatives Considered\nKafka directly.\n"
                "## Consequences\nExtra polling latency.\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)


if __name__ == "__main__":
    unittest.main()
