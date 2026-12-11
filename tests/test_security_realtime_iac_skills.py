#!/usr/bin/env python3
"""Automated verification tests for the 7 Tier-1/2/3 skills added to open-skillbook."""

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

TIER2_SKILLS = [
    "file-uploads-and-storage-safety",
    "realtime-streaming-and-ws",
    "e2e-and-browser-testing",
    "llm-eval-and-structured-outputs",
    "spec-grilling-and-safe-refactor",
    "feature-flags-and-experimentation",
    "iac-and-kubernetes-hardening",
]


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    payload = json.loads(res.stdout)
    return res.returncode, payload


class Tier2SkillsTests(unittest.TestCase):
    def test_validator_and_catalog_reach_30_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertGreaterEqual(len(SKILL_PATHS), 30)
        for name in TIER2_SKILLS:
            self.assertIn(name, SKILL_PATHS)
            self.assertRegex(res.stdout, rf"PASS:\s+[a-z-]+/{name}\b")

    def test_portability_compactness_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in TIER2_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 100, f"{name} SKILL.md exceeds 100 lines")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_audit_upload_paths_flags_and_passes(self) -> None:
        script = SKILL_PATHS["file-uploads-and-storage-safety"] / "scripts" / "audit_upload_paths.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad"
            bad.mkdir()
            (bad / "upload.py").write_text(
                "import os, zipfile\n"
                "from PIL import Image\n"
                "Image.MAX_IMAGE_PIXELS = None\n"
                "def handle(f):\n"
                "    dest = os.path.join('/uploads', f.filename)\n"
                "    zipfile.ZipFile(dest).extractall('/tmp/out')\n",
                encoding="utf-8",
            )
            (bad / "dl.js").write_text(
                "const p = path.join('/uploads', req.file.originalname);\n"
                "res.setHeader('Content-Type', 'image/svg+xml');\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertTrue(
                {
                    "disabled-pixel-limit",
                    "unsafe-archive-extractall",
                    "raw-upload-filename-path",
                    "inline-svg-content-type",
                }.issubset(rules)
            )

            good = tpath / "good"
            good.mkdir()
            (good / "safe_upload.py").write_text(
                "import uuid, tarfile\n"
                "from pathlib import Path\n"
                "def store(blob_bytes: bytes):\n"
                "    key = f'uploads/{uuid.uuid4().hex}.bin'\n"
                "    Path(key).write_bytes(blob_bytes)\n"
                "def unpack(src, dest):\n"
                "    with tarfile.open(src) as tf:\n"
                "        tf.extractall(dest, filter='data')\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_realtime_flags_and_passes(self) -> None:
        script = SKILL_PATHS["realtime-streaming-and-ws"] / "scripts" / "audit_realtime.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad"
            bad.mkdir()
            (bad / "ws.py").write_text(
                "async def ws_chat(ws):\n"
                "    await ws.accept()\n"
                "    msg = await ws.receive_text()\n"
                "    url = 'wss://api.example.com/ws?token=abc'\n",
                encoding="utf-8",
            )
            (bad / "client.ts").write_text(
                "wss.on('connection', (sock) => { sock.send('hi'); });\n"
                "const decoded = jwt.verify(tok, SECRET);\n"
                "function onClose() { setTimeout(() => reconnect(), 1000); }\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertTrue(
                {
                    "ws-accept-before-auth-or-origin",
                    "ws-missing-frame-or-idle-bound",
                    "ws-secret-in-query-string",
                    "ws-connection-missing-origin-or-auth",
                    "ws-fixed-reconnect-no-jitter",
                    "ws-unpinned-jwt-verify",
                }.issubset(rules)
            )

            good = tpath / "good"
            good.mkdir()
            (good / "ws_safe.py").write_text(
                "async def ws_chat(ws):\n"
                "    verify_origin(ws.headers.get('origin'))\n"
                "    await ws.accept()\n"
                "    msg = await asyncio.wait_for(ws.receive_text(), timeout=30)\n",
                encoding="utf-8",
            )
            (good / "client_safe.ts").write_text(
                "wss.on('connection', (sock, req) => {\n"
                "  if (!allowed_origins.includes(req.headers.origin)) return sock.close();\n"
                "});\n"
                "const decoded = jwt.verify(tok, SECRET, { algorithms: ['HS256'] });\n"
                "setTimeout(() => reconnect(), Math.floor(base * Math.random()));\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_e2e_flags_flakes_and_accepts_semantic_specs(self) -> None:
        script = SKILL_PATHS["e2e-and-browser-testing"] / "scripts" / "audit_e2e.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad.spec.ts"
            bad.write_text(
                "test.only('checkout', async ({ page }) => {\n"
                "  await page.waitForLoadState('networkidle');\n"
                "  await page.waitForTimeout(1500);\n"
                "  await page.locator('.btn').nth(2).click();\n"
                "  expect(await page.getByText('Done').isVisible()).toBe(true);\n"
                "});\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertEqual(
                rules,
                {
                    "committed-test-only",
                    "networkidle-wait-trap",
                    "arbitrary-sleep-wait",
                    "brittle-index-or-xpath-selector",
                    "non-retrying-visibility-check",
                },
            )

            good = tpath / "good.spec.ts"
            good.write_text(
                "test('checkout persists', async ({ page }) => {\n"
                "  await page.getByRole('button', { name: 'Pay now' }).click();\n"
                "  await expect(page.getByText('Confirmed')).toBeVisible();\n"
                "});\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_check_eval_suite_catches_leakage_and_judge_flip(self) -> None:
        script = SKILL_PATHS["llm-eval-and-structured-outputs"] / "scripts" / "check_eval_suite.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_eval.jsonl"
            rows = [
                {"id": "1", "prompt": "Refund order?", "in_few_shot": True, "schema_valid": True, "expected": "yes", "actual": "yes", "judge_ab_winner": "A", "judge_ba_winner": "B"},
                {"id": "2", "prompt": "Refund order?", "schema_valid": False, "expected": "no", "actual": "yes", "judge_ab_winner": "A", "judge_ba_winner": "B"},
            ]
            bad.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertTrue(
                {
                    "few-shot-eval-leakage",
                    "duplicate-eval-prompts",
                    "schema-validity-below-threshold",
                    "semantic-pass-below-threshold",
                    "judge-position-bias-detected",
                }.issubset(rules)
            )

            good = tpath / "good_eval.jsonl"
            ok_rows = [
                {"id": "1", "prompt": "Cancel item A", "schema_valid": True, "expected": "cancel", "actual": "cancel", "judge_ab_winner": "A", "judge_ba_winner": "A"},
                {"id": "2", "prompt": "Unknown query", "schema_valid": True, "expected": "abstain", "actual": "abstain", "judge_ab_winner": "B", "judge_ba_winner": "B"},
            ]
            good.write_text("\n".join(json.dumps(r) for r in ok_rows), encoding="utf-8")
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)
            self.assertEqual(data_ok["summary"]["judge_swap_agreement"], 1.0)

    def test_check_srm_and_flags_math_and_random_detection(self) -> None:
        script = SKILL_PATHS["feature-flags-and-experimentation"] / "scripts" / "check_srm_and_flags.py"
        code_srm, data_srm = _run_json(script, "--expected", "50,50", "--observed", "12400,11100")
        self.assertEqual(code_srm, 1)
        self.assertTrue(data_srm["srm"]["srm_detected"])
        self.assertGreater(data_srm["srm"]["chi_square"], 70.0)
        self.assertLess(data_srm["srm"]["p_value"], 0.001)

        code_bal, data_bal = _run_json(script, "--expected", "50,50", "--observed", "10020,9980")
        self.assertEqual(code_bal, 0)
        self.assertFalse(data_bal["srm"]["srm_detected"])

        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            (tpath / "ab.ts").write_text(
                "function assignVariant() { return Math.random() < 0.5 ? 'A' : 'B'; }\n",
                encoding="utf-8",
            )
            code_f, data_f = _run_json(script, str(tpath))
            self.assertEqual(code_f, 1)
            self.assertEqual(data_f["findings"][0]["rule"], "non-deterministic-ab-assignment")

    def test_audit_iac_flags_and_passes(self) -> None:
        script = SKILL_PATHS["iac-and-kubernetes-hardening"] / "scripts" / "audit_iac.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad"
            bad.mkdir()
            (bad / "deploy.yaml").write_text(
                "kind: Deployment\n"
                "spec:\n"
                "  template:\n"
                "    spec:\n"
                "      hostNetwork: true\n"
                "      containers:\n"
                "        - name: app\n"
                "          image: myorg/app:latest\n"
                "          securityContext:\n"
                "            privileged: true\n",
                encoding="utf-8",
            )
            (bad / "docker-compose.yml").write_text(
                "services:\n"
                "  db:\n"
                "    image: postgres:16\n"
                "    ports:\n"
                "      - '5432:5432'\n",
                encoding="utf-8",
            )
            (bad / "main.tf").write_text(
                'resource "aws_security_group" "ssh" {\n'
                '  ingress { from_port = 22\n  cidr_blocks = ["0.0.0.0/0"] }\n'
                "}\n"
                'resource "aws_subnet" "s" {\n'
                "  count = length(var.cidrs)\n"
                "}\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertTrue(
                {
                    "privileged-container",
                    "host-namespace-sharing",
                    "mutable-latest-image",
                    "k8s-missing-run-as-non-root",
                    "k8s-missing-no-priv-escalation",
                    "k8s-missing-resource-limits",
                    "compose-open-datastore-port",
                    "tf-open-cidr-ingress",
                    "tf-count-length-index-shift",
                }.issubset(rules)
            )

            good = tpath / "good"
            good.mkdir()
            (good / "deploy.yaml").write_text(
                "kind: Deployment\n"
                "spec:\n"
                "  template:\n"
                "    spec:\n"
                "      securityContext:\n"
                "        runAsNonRoot: true\n"
                "      containers:\n"
                "        - name: app\n"
                "          image: myorg/app:1.4.2\n"
                "          securityContext:\n"
                "            allowPrivilegeEscalation: false\n"
                "          resources:\n"
                "            limits:\n"
                "              cpu: '500m'\n",
                encoding="utf-8",
            )
            (good / "docker-compose.yml").write_text(
                "services:\n"
                "  db:\n"
                "    image: postgres:16.4\n"
                "    ports:\n"
                "      - '127.0.0.1:5432:5432'\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)


if __name__ == "__main__":
    unittest.main()
