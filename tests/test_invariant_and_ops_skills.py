#!/usr/bin/env python3
"""Automated verification tests for auth, CI/CD, payments, test-audit, perf, and data-correctness skills."""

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

BATCH3_SKILLS = [
    "auth-session-and-rbac-architect",
    "cicd-and-container-hardening",
    "payments-ledger-and-billing-safety",
    "behavioral-test-and-mutation-audit",
    "performance-and-concurrency-laws",
    "data-correctness-and-invariants",
]


class InvariantAndOpsSkillsTests(unittest.TestCase):
    def test_validator_passes_all_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertGreaterEqual(len(SKILL_PATHS), 23)
        for name in BATCH3_SKILLS:
            self.assertRegex(res.stdout, rf"PASS:\s+(?:[a-z-]+/)?{name}\b")

    def test_portability_line_budget_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in BATCH3_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 160, f"{name} SKILL.md exceeds compact target")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_audit_auth_detects_jwt_cookie_and_compare_hazards(self) -> None:
        script = SKILL_PATHS["auth-session-and-rbac-architect"] / "scripts" / "audit_auth.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "auth.py"
            bad.write_text(
                "payload = jwt.decode(tok, options={'verify_signature': False})\n"
                "cookie_cfg = {'httpOnly': False}\n"
                "ok = signature == user_sig\n",
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(script), str(bad), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("jwt-verify-disabled", rules)
            self.assertIn("weak-cookie-flag", rules)
            self.assertIn("non-constant-time-compare", rules)

            good = tpath / "auth_ok.py"
            good.write_text(
                "import hmac\n"
                "payload = jwt.decode(tok, key, algorithms=['RS256'], issuer='acme', audience='api')\n"
                "ok = hmac.compare_digest(expected_hmac, user_sig)\n",
                encoding="utf-8",
            )
            ok = subprocess.run([sys.executable, str(script), str(good), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_audit_pipeline_and_docker_detects_pwn_request_and_layer_secrets(self) -> None:
        script = SKILL_PATHS["cicd-and-container-hardening"] / "scripts" / "audit_pipeline_and_docker.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            wf = tpath / ".github" / "workflows" / "pr.yml"
            wf.parent.mkdir(parents=True)
            wf.write_text(
                "on: pull_request_target\n"
                "jobs:\n"
                "  test:\n"
                "    steps:\n"
                "      - uses: actions/checkout@v4\n"
                "        with:\n"
                "          ref: ${{ github.event.pull_request.head.sha }}\n"
                "      - run: echo ${{ github.event.pull_request.title }}\n",
                encoding="utf-8",
            )
            df = tpath / "Dockerfile"
            df.write_text("FROM node:latest\nARG API_KEY\nCOPY . .\n", encoding="utf-8")

            res = subprocess.run([sys.executable, str(script), str(tpath), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("pwn-request-checkout", rules)
            self.assertIn("workflow-expression-injection", rules)
            self.assertIn("unpinned-action-ref", rules)
            self.assertIn("dockerfile-baked-secret", rules)
            self.assertIn("dockerfile-runs-as-root", rules)

            clean = Path(tmp) / "clean"
            clean_wf = clean / ".github" / "workflows" / "ci.yml"
            clean_wf.parent.mkdir(parents=True)
            clean_wf.write_text(
                "on: pull_request\n"
                "permissions: contents: read\n"
                "jobs:\n"
                "  test:\n"
                "    steps:\n"
                "      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683\n"
                "      - run: npm test\n",
                encoding="utf-8",
            )
            (clean / "Dockerfile").write_text("FROM node:20.18-slim\nUSER 10001:10001\nCMD [\"node\", \"index.js\"]\n", encoding="utf-8")
            ok = subprocess.run([sys.executable, str(script), str(clean), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_check_money_safety_detects_float_and_client_price(self) -> None:
        script = SKILL_PATHS["payments-ledger-and-billing-safety"] / "scripts" / "check_money_safety.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "checkout.ts"
            bad.write_text(
                "const total = parseFloat(price) * 1.08;\n"
                "await stripe.paymentIntents.create({ amount: req.body.amount, currency: 'usd' });\n",
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(script), str(bad), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("float-currency-cast", rules)
            self.assertIn("client-amount-trust", rules)

            good = tpath / "checkout_ok.py"
            good.write_text(
                "from decimal import Decimal\n"
                "total_cents = int((Decimal(unit_cents) * Decimal('1.08')).to_integral_value())\n",
                encoding="utf-8",
            )
            ok = subprocess.run([sys.executable, str(script), str(good), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_audit_tests_flags_tautology_skips_and_sleep(self) -> None:
        script = SKILL_PATHS["behavioral-test-and-mutation-audit"] / "scripts" / "audit_tests.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "test_bad.py"
            bad.write_text(
                "@pytest.mark.skip\n"
                "def test_ok():\n"
                "    time.sleep(1)\n"
                "    assert True\n",
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(script), str(bad), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("skipped-test", rules)
            self.assertIn("sleep-in-test", rules)
            self.assertIn("tautological-assertion", rules)

            good = tpath / "test_good.py"
            good.write_text("def test_add():\n    assert 2 + 2 == 4\n", encoding="utf-8")
            ok = subprocess.run([sys.executable, str(script), str(good), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_audit_perf_hazards_ast_sync_in_async(self) -> None:
        script = SKILL_PATHS["performance-and-concurrency-laws"] / "scripts" / "audit_perf_hazards.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "svc.py"
            bad.write_text(
                "async def handler():\n"
                "    time.sleep(0.5)\n"
                "    return requests.get('https://api.example.com')\n",
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(script), str(bad), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("sync-call-in-async", rules)

            good = tpath / "svc_ok.py"
            good.write_text(
                "def sync_helper():\n"
                "    time.sleep(0.1)\n"
                "async def ok():\n"
                "    await asyncio.sleep(0.1)\n",
                encoding="utf-8",
            )
            ok = subprocess.run([sys.executable, str(script), str(good), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_check_data_hazards_encoding_utcnow_and_sort(self) -> None:
        script = SKILL_PATHS["data-correctness-and-invariants"] / "scripts" / "check_data_hazards.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            (tpath / "io_bad.py").write_text(
                "ts = datetime.utcnow()\n"
                "text = open('f.txt', 'r').read()\n"
                "raw = open('bin.dat', 'rb').read()\n",
                encoding="utf-8",
            )
            (tpath / "sort_bad.ts").write_text(
                "const nums = [10, 2].sort();\n"
                "const d = new Date('2026-03-01');\n",
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(script), str(tpath), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            findings = json.loads(res.stdout)["findings"]
            rules = {f["rule"] for f in findings}
            self.assertIn("naive-datetime-utcnow", rules)
            self.assertIn("open-missing-encoding", rules)
            self.assertIn("bare-js-sort", rules)
            self.assertIn("js-date-only-utc-shift", rules)
            # Binary mode open('bin.dat', 'rb') on line 3 must NOT trigger
            self.assertFalse(any(f["location"] == "io_bad.py:3" for f in findings))


if __name__ == "__main__":
    unittest.main()
