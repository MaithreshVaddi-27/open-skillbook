#!/usr/bin/env python3
"""Tests for the next-generation architecture wave: new auditors, merges, skill-authoring."""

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


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode, json.loads(res.stdout)


class ArchitectureWaveTests(unittest.TestCase):
    def test_catalog_is_50_skills_with_merges_applied(self) -> None:
        self.assertEqual(len(SKILL_PATHS), 50)
        for retired in ("api-contract-and-security-audit", "cloud-finops-and-cost-guardrails", "web-motion-engineering"):
            self.assertNotIn(retired, SKILL_PATHS)
        # Moved capabilities landed in their hosts.
        evo = SKILL_PATHS["api-and-schema-evolution"]
        self.assertTrue((evo / "assets" / "problem-details.example.json").is_file())
        self.assertTrue((evo / "references" / "security-audit-template.md").is_file())
        iac = SKILL_PATHS["iac-and-kubernetes-hardening"]
        self.assertTrue((iac / "scripts" / "audit_finops_iac.py").is_file())
        self.assertTrue((iac / "references" / "finops-audit-template.md").is_file())
        craft = SKILL_PATHS["interface-craft-and-hig"]
        self.assertTrue((craft / "references" / "motion-patterns-and-performance.md").is_file())
        self.assertTrue((craft / "references" / "reduced-motion-and-accessibility.md").is_file())

    def test_skill_authoring_skill_present_and_standard_shaped(self) -> None:
        sdir = SKILL_PATHS["skill-authoring"]
        text = (sdir / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## Examples", text)
        self.assertIn("## Limitations", text)
        self.assertLessEqual(len(text.splitlines()), 100)
        self.assertTrue((sdir / "references" / "audit-template.md").is_file())

    def test_resilient_auditor_flags_unbounded_retry_and_passes_clean(self) -> None:
        script = SKILL_PATHS["resilient-backend-workflows"] / "scripts" / "audit_resilient.py"
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.py"
            bad.write_text(
                "import time\n"
                "def send_job(q, msg):\n"
                "    while True:\n"
                "        try:\n"
                "            q.publish(msg)\n"
                "            return\n"
                "        except Exception:\n"
                "            time.sleep(2)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertIn("unbounded-retry-loop", {f["rule"] for f in data["findings"]})

            good = Path(tmp) / "good.py"
            good.write_text(
                "import random, time\n"
                "MAX_ATTEMPTS = 3\n"
                "def send_job(q, msg):\n"
                "    for attempt in range(MAX_ATTEMPTS):\n"
                "        try:\n"
                "            q.publish(msg, idempotency_key=msg['id'])\n"
                "            return\n"
                "        except Exception:\n"
                "            time.sleep(min(8, 2 ** attempt) + random.uniform(0, 1))  # backoff with jitter\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(good))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

    def test_verification_evidence_checker_flags_and_passes_clean(self) -> None:
        script = SKILL_PATHS["change-verification-gate"] / "scripts" / "check_verification_evidence.py"
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "report.md"
            bad.write_text("# Report\nVerdict: PASS\nRan tests.\n", encoding="utf-8")
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertIn("missing-snapshot-pin", {f["rule"] for f in data["findings"]})

            good = Path(tmp) / "report-good.md"
            good.write_text(
                "# Verification\nSnapshot: commit abc123 staged diff\nVerdict: PASS\n"
                "Commands:\n```\npytest -q (exit 0)\n```\nBrowser checks: UNVERIFIED (no browser access)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(good))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

    def test_agent_surface_flags_stripe_live_secret_literal(self) -> None:
        script = SKILL_PATHS["ai-agent-and-llm-security"] / "scripts" / "audit_agent_surface.py"
        fake = "sk_live_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "app.js"
            target.write_text(f'const stripeKey = "{fake}";\n', encoding="utf-8")
            code, data = _run_json(script, str(target))
            self.assertEqual(code, 1)
            self.assertIn("hardcoded-provider-secret", {f["rule"] for f in data["findings"]})
            self.assertNotIn(fake, json.dumps(data))

    def test_pipeline_auditor_flags_ai_agent_vectors(self) -> None:
        script = SKILL_PATHS["cicd-and-container-hardening"] / "scripts" / "audit_pipeline_and_docker.py"
        with tempfile.TemporaryDirectory() as tmp:
            wf = Path(tmp) / ".github" / "workflows"
            wf.mkdir(parents=True)
            (wf / "agent.yml").write_text(
                "name: agent\n"
                "on: [issue_comment]\n"
                "permissions: contents: read\n"
                "jobs:\n"
                "  review:\n"
                "    runs-on: ubuntu-latest\n"
                "    steps:\n"
                "      - uses: anthropics/claude-code-action@0123456789abcdef0123456789abcdef01234567\n"
                "        with:\n"
                '          prompt: "Review: ${{ github.event.issue.title }}"\n'
                '          allowed_non_write_users: "*"\n'
                "          claude_args: --danger-full-access\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(Path(tmp)))
            rules = {f["rule"] for f in data["findings"]}
            self.assertIn("ai-prompt-expression-injection", rules)
            self.assertIn("wildcard-ai-allowlist", rules)
            self.assertIn("dangerous-ai-sandbox-config", rules)

    def test_distribution_smoke_script_compiles_and_documents_agents(self) -> None:
        script = ROOT / "scripts" / "distribution_smoke.py"
        self.assertTrue(script.is_file())
        compile(script.read_text(encoding="utf-8"), str(script), "exec")
        text = script.read_text(encoding="utf-8")
        for flag in ("claude-code", "opencode", "codex", "cursor", "droid", "gemini-cli", "github-copilot", "antigravity-cli"):
            self.assertIn(flag, text)

    def test_generated_manifests_are_in_sync(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "generate_manifests.py"), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)


if __name__ == "__main__":
    unittest.main()
