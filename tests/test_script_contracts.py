#!/usr/bin/env python3
"""Contract tests for registered auditors, safe runners, and manifest generation."""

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
AUDIT_PROJECT = ROOT / "scripts" / "audit_project.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


audit_project = _load("audit_project_contract", AUDIT_PROJECT)
harness_smoke = _load("harness_smoke_contract", ROOT / "scripts" / "harness_smoke.py")
gen_manifests = _load("generate_manifests_contract", ROOT / "scripts" / "generate_manifests.py")


class ScriptContractTests(unittest.TestCase):
    def test_p1_only_findings_exit_1_and_complete_in_umbrella_runner(self) -> None:
        """Regression for AUD-01: P0-only exit checks broke audit_project.py with exit 2."""
        cases = [
            ("numerical-stability", [("app.py", "x = 0.1\nif x == 0.85:\n    pass\n")]),
            ("browser-storage", [("index.html", ""), ("app.js", 'localStorage.setItem("draft", val);\n')]),
            ("interface-craft", [("index.html", ""), ("styles.css", ".hero { height: 100vh; }\n")]),
            ("finops-iac", [("main.tf", 'resource "aws_ebs_volume" "v" { type = "gp2" }\n')]),
            (
                "regex-parsing",
                [("re_loop.py", "import re\ndef f(xs):\n    for x in xs:\n        re.compile(r'abc')\n")],
            ),
            (
                "fixtures-pii",
                [("app.py", "x = 1\n"), ("factory_seed.py", 'EMAIL = "alice@gmail.com"\n')],
            ),
        ]
        for auditor_id, files in cases:
            with self.subTest(auditor=auditor_id):
                with tempfile.TemporaryDirectory() as tmp:
                    tpath = Path(tmp)
                    for fname, content in files:
                        (tpath / fname).write_text(content, encoding="utf-8")
                    res = subprocess.run(
                        [sys.executable, str(AUDIT_PROJECT), str(tpath), "--only", auditor_id, "--json"],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                    report = json.loads(res.stdout)
                    self.assertTrue(report["complete"], report["errors"])
                    self.assertEqual(report["errors"], [])
                    self.assertTrue(report["findings"])
                    self.assertEqual({f["severity"] for f in report["findings"]}, {"P1"})

    def test_every_registered_auditor_emits_valid_json_and_count_on_clean_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clean = Path(tmp)
            (clean / "docs" / "adr").mkdir(parents=True)
            (clean / "main.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
            (clean / "index.html").write_text("<!doctype html><html><body>ok</body></html>\n", encoding="utf-8")
            (clean / "style.css").write_text(".box { display: grid; }\n", encoding="utf-8")
            (clean / "0001.sql").write_text("-- empty\n", encoding="utf-8")
            (clean / "Dockerfile").write_text("FROM alpine:3.20\nUSER nobody\n", encoding="utf-8")
            (clean / "main.tf").write_text("# empty\n", encoding="utf-8")
            (clean / "package.json").write_text(json.dumps({"dependencies": {"zod": "^3.23.8"}}), encoding="utf-8")
            (clean / "app.spec.ts").write_text("// ok\n", encoding="utf-8")

            surfaces = audit_project._discover_surfaces(clean)
            plan = audit_project._select_auditors(clean, surfaces)
            self.assertGreaterEqual(len(plan), 28)

            for auditor_id, script, arg in plan:
                with self.subTest(auditor=auditor_id):
                    res = subprocess.run(
                        [sys.executable, str(script), str(arg), "--json"],
                        capture_output=True,
                        text=True,
                        timeout=30,
                        check=False,
                    )
                    self.assertIn(res.returncode, (0, 1), res.stderr)
                    data = json.loads(res.stdout)
                    self.assertIsInstance(data.get("findings"), list)
                    self.assertEqual(data.get("count"), len(data["findings"]), f"{auditor_id} missing/mismatched `count`")

    def test_non_iac_yaml_does_not_trigger_iac_auditors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            (tpath / "config.yaml").write_text("theme: dark\nretries: 3\n", encoding="utf-8")
            surfaces = audit_project._discover_surfaces(tpath)
            self.assertNotIn("iac", surfaces)

            (tpath / "deploy.yaml").write_text(
                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web\n",
                encoding="utf-8",
            )
            self.assertIn("iac", audit_project._discover_surfaces(tpath))

    def test_crlf_unicode_and_symlink_safety_on_registered_auditors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            outside = tpath / "outside.py"
            outside.write_text("x = 0.1\nif x == 0.85:\n    pass\n", encoding="utf-8")
            target = tpath / "proj"
            target.mkdir()
            (target / "café.py").write_bytes(b"def ok():\r\n    return 1\r\n")
            link = target / "escaped.py"
            try:
                link.symlink_to(outside)
            except OSError:
                self.skipTest("symlinks unavailable in this environment")
            res = subprocess.run(
                [sys.executable, str(AUDIT_PROJECT), str(target), "--only", "numerical-stability", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(json.loads(res.stdout)["total_findings"], 0)

    def test_no_shell_true_in_repo_scripts(self) -> None:
        import ast

        for script_name in ("audit_project.py", "harness_smoke.py", "trigger_eval.py", "distribution_smoke.py"):
            tree = ast.parse((ROOT / "scripts" / script_name).read_text(encoding="utf-8"), filename=script_name)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            self.fail(f"{script_name}:{node.lineno} passes shell=True")

    def test_harness_smoke_parses_structured_json_and_windows_paths(self) -> None:
        claude_event = json.dumps({
            "type": "assistant",
            "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "root-cause-debugger"}}]},
        })
        non_tool_line = json.dumps({"type": "tool_use", "name": "Bash", "input": {"command": "ls root-cause-debugger"}})
        self.assertTrue(harness_smoke.invoked_in_output("claude", claude_event))
        self.assertFalse(harness_smoke.invoked_in_output("claude", non_tool_line))
        self.assertTrue(harness_smoke.invoked_in_output("agy", r"loaded .agents\skills\root-cause-debugger\SKILL.md"))
        self.assertTrue(harness_smoke.invoked_in_output("droid", r"loaded .factory\skills\root-cause-debugger\SKILL.md"))

    def test_generate_manifests_scopes_version_to_frontmatter_and_escapes_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sdir = Path(tmp) / 'quoted-skill'
            sdir.mkdir()
            (sdir / "SKILL.md").write_text(
                '---\nname: quoted-skill\ndescription: Handle "quoted" strings cleanly. Use when quoting. Do not use elsewhere.\n'
                'metadata:\n  version: "1.0.0"\n---\n\n```yaml\nmetadata:\n  version: "9.9.9"\n```\n',
                encoding="utf-8",
            )
            changed = gen_manifests.set_skill_version(sdir, "2.0.0")
            self.assertTrue(changed)
            updated = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn('  version: "2.0.0"', updated)
            self.assertIn('  version: "9.9.9"', updated)
            yaml_text = gen_manifests.openai_yaml(sdir)
            self.assertIn('\\"quoted\\"', yaml_text)

    def test_audit_project_parallel_matches_sequential_deterministically(self) -> None:
        seq = audit_project.run_project_audit(ROOT, jobs=1)
        par = audit_project.run_project_audit(ROOT, jobs=4)
        self.assertTrue(seq["complete"], seq["errors"])
        self.assertTrue(par["complete"], par["errors"])
        self.assertEqual(seq["auditors_run"], par["auditors_run"])
        self.assertEqual(seq["findings"], par["findings"])
        self.assertIn(".pytest_cache", audit_project.SKIP_DIRS)
        self.assertIn("target", audit_project.SKIP_DIRS)

    def test_render_harness_matrix_detects_stale_doc_block(self) -> None:
        rhm = _load("render_harness_matrix_contract", ROOT / "scripts" / "render_harness_matrix.py")
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "HARNESS_SUPPORT_MATRIX.md"
            doc.write_text(
                "Header\n<!-- GENERATED_HARNESS_MATRIX:START -->\nstale\n<!-- GENERATED_HARNESS_MATRIX:END -->\nFooter\n",
                encoding="utf-8",
            )
            errs = rhm.sync_doc_matrix(doc, "| fresh |", write=False)
            self.assertEqual(len(errs), 1)
            self.assertEqual(rhm.sync_doc_matrix(doc, "| fresh |", write=True), [])
            self.assertEqual(rhm.sync_doc_matrix(doc, "| fresh |", write=False), [])


if __name__ == "__main__":
    unittest.main()
