#!/usr/bin/env python3
"""Tests for router/trigger precision, comment negative-fixtures, and scripts/audit_project.py."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
SKILL_PATHS = {p.parent.name: p.parent for p in SKILLS_DIR.rglob("SKILL.md")}
AUDIT_PROJECT = ROOT / "scripts" / "audit_project.py"


class RouterAndRunnerTests(unittest.TestCase):
    def test_every_skill_has_use_when_and_do_not_use_boundaries(self) -> None:
        for name, sdir in sorted(SKILL_PATHS.items()):
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("use when", text.lower(), f"{name}: missing positive trigger")
            self.assertIn("do not use", text.lower(), f"{name}: missing negative trigger boundary")

    def test_eval_cases_sync_with_router_and_plugin_manifest(self) -> None:
        router = (SKILL_PATHS["using-skillbook"] / "SKILL.md").read_text(encoding="utf-8")
        manifest = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        manifest_names = {Path(rel).name for rel in manifest["skills"]}
        cases = [
            json.loads(line)
            for line in (ROOT / "evals" / "cases.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual({c["expected_skill"] for c in cases}, set(SKILL_PATHS))
        for case in cases:
            skill = case["expected_skill"]
            self.assertIn(skill, SKILL_PATHS)
            self.assertIn(skill, manifest_names)
            if skill != "using-skillbook":
                self.assertIn(skill, router)

    def test_regex_linters_ignore_commented_examples(self) -> None:
        checks = [
            (
                SKILL_PATHS["frontend-state-and-data-fetching"] / "scripts" / "audit_frontend_state.py",
                "comp.tsx",
                "// localStorage.getItem('recent')\n// useEffect(() => { fetch('/api'); }, []);\n",
            ),
            (
                SKILL_PATHS["web-performance-and-cwv"] / "scripts" / "audit_web_perf.py",
                "page.html",
                "<!-- <script src=\"https://cdn.example/a.js\"></script> -->\n"
                "<!-- <img class=\"hero\" src=\"/a.png\" loading=\"lazy\"> -->\n",
            ),
            (
                SKILL_PATHS["aria-widgets-and-keyboard-a11y"] / "scripts" / "audit_aria_widgets.py",
                "ui.tsx",
                "// <div onClick={open}>Open</div>\n/* <input tabIndex={3} /> */\n",
            ),
            (
                SKILL_PATHS["e2e-and-browser-testing"] / "scripts" / "audit_e2e.py",
                "auth.spec.ts",
                "// await page.waitForTimeout(1000);\n// test.only('x', () => {});\n",
            ),
            (
                SKILL_PATHS["realtime-streaming-and-ws"] / "scripts" / "audit_realtime.py",
                "ws.ts",
                "// setTimeout(() => reconnect(), 1000);\n// wss.on('connection', (s) => {});\n",
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            for script, fname, content in checks:
                f = tpath / fname
                f.write_text(content, encoding="utf-8")
                res = subprocess.run(
                    [sys.executable, str(script), str(f), "--json"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(res.returncode, 0, f"{script.name} false-flagged comments: {res.stdout}")
                self.assertEqual(json.loads(res.stdout)["count"], 0, script.name)

    def test_audit_project_multi_surface_detection_and_clean_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_app"
            (bad / "docs" / "adr").mkdir(parents=True)
            (bad / ".env.example").write_text("APP_NAME=demo\n", encoding="utf-8")
            (bad / "app.py").write_text(
                "import os, time\n"
                "KEY = os.getenv('UNLISTED_SECRET_VAR')\n"
                "async def handler():\n"
                "    time.sleep(1)\n",
                encoding="utf-8",
            )
            (bad / "package.json").write_text(
                json.dumps({"dependencies": {"express": "latest"}}),
                encoding="utf-8",
            )
            (bad / "docker-compose.yml").write_text(
                "services:\n  db:\n    image: postgres:16\n    ports:\n      - '5432:5432'\n",
                encoding="utf-8",
            )
            (bad / "docs" / "adr" / "0001-init.md").write_text("# ADR-0001\n", encoding="utf-8")

            res = subprocess.run(
                [sys.executable, str(AUDIT_PROJECT), str(bad), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 1)
            report = json.loads(res.stdout)
            self.assertTrue(report["has_blocking"])
            auditor_ids = {item["auditor"] for item in report["auditors_run"]}
            self.assertTrue({"perf-concurrency", "env-and-cycles", "dependencies", "iac-k8s", "adr-craft"}.issubset(auditor_ids))
            rules = {f["rule"] for f in report["findings"]}
            self.assertTrue(
                {"sync-call-in-async", "undocumented-env-var", "floating-dependency-spec", "compose-open-datastore-port"}.issubset(rules)
            )

            # Confirm --only scoping limits executed auditors cleanly
            res_only = subprocess.run(
                [sys.executable, str(AUDIT_PROJECT), str(bad), "--only", "dependencies", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_only.returncode, 1)
            only_report = json.loads(res_only.stdout)
            self.assertEqual([r["auditor"] for r in only_report["auditors_run"]], ["dependencies"])

            good = tpath / "good_app"
            good.mkdir()
            (good / ".env.example").write_text("PORT=8000\n", encoding="utf-8")
            (good / "main.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
            (good / "package.json").write_text(json.dumps({"dependencies": {"zod": "^3.23.8"}}), encoding="utf-8")
            res_ok = subprocess.run(
                [sys.executable, str(AUDIT_PROJECT), str(good), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)
            ok_report = json.loads(res_ok.stdout)
            self.assertFalse(ok_report["has_blocking"])
            self.assertEqual(ok_report["total_findings"], 0)

    def test_audit_project_incomplete_keeps_valid_findings(self) -> None:
        spec = importlib.util.spec_from_file_location("audit_project", AUDIT_PROJECT)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            helpers = {
                "missing": None,
                "bad-json": "print('not JSON')",
                "empty-output": "pass",
                "unexpected-exit": "raise SystemExit(3)",
                "contradiction": "print('{\"findings\": []}'); raise SystemExit(1)",
                "valid-blocker": "print('{\"findings\": [{\"severity\": \"P1\"}]}'); raise SystemExit(1)",
            }
            plan = []
            for name, code in helpers.items():
                script = target / (name + ".py")
                if code is not None:
                    script.write_text(code, encoding="utf-8")
                plan.append((name, script, target))
            with patch.object(runner, "_select_auditors", return_value=plan):
                report = runner.run_project_audit(target)
            self.assertFalse(report["complete"])
            self.assertTrue(report["has_blocking"])
            self.assertEqual(len(report["errors"]), 5)
            self.assertEqual(report["total_findings"], 1)
            self.assertEqual(report["findings"][0]["auditor"], "valid-blocker")

    def test_audit_project_rejects_invalid_explicit_selection(self) -> None:
        for flags in (["--only", ""], ["--only", "unknown"],
                      ["--only", "dependencies", "--skip", "dependencies"]):
            with self.subTest(flags=flags):
                res = subprocess.run(
                    [sys.executable, str(AUDIT_PROJECT), str(ROOT), "--json", *flags],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
                report = json.loads(res.stdout)
                self.assertFalse(report["complete"])
                self.assertTrue(report["errors"])

    def test_audit_project_on_repo_returns_zero_findings(self) -> None:
        res = subprocess.run(
            [sys.executable, str(AUDIT_PROJECT), str(ROOT), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertEqual(payload["total_findings"], 0, payload["findings"])
        self.assertGreaterEqual(len(payload["auditors_run"]), 25)


if __name__ == "__main__":
    unittest.main()
