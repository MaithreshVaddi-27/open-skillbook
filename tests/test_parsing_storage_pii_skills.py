#!/usr/bin/env python3
"""Automated verification tests for the 3 skills added in v1.5.0."""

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

TIER6_SKILLS = [
    "regex-safety-and-bounded-parsing",
    "browser-storage-and-offline-sync",
    "synthetic-fixtures-and-pii-scrubbing",
]


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode, json.loads(res.stdout)


class Tier6SkillsTests(unittest.TestCase):
    def test_validator_and_catalog_reach_48_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertGreaterEqual(len(SKILL_PATHS), 48)
        for name in TIER6_SKILLS:
            self.assertIn(name, SKILL_PATHS)
            self.assertRegex(res.stdout, rf"PASS:\s+(?:engineering|web|security)/{name}\b")

    def test_portability_compactness_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in TIER6_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 100, f"{name} SKILL.md exceeds 100 lines")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_audit_regex_and_parsing_flags_redos_and_passes_clean(self) -> None:
        script = SKILL_PATHS["regex-safety-and-bounded-parsing"] / "scripts" / "audit_regex_and_parsing.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_parser.py"
            bad.write_text(
                "import re, yaml\n"
                "import xml.etree.ElementTree as ET\n"
                "EMAIL_RE = re.compile(r'^([a-z0-9._-]+)+@example\\.com$')\n"
                "def search_items(q, text):\n"
                "    for _ in range(2):\n"
                "        pat = re.compile(q)\n"
                "    return yaml.load(text) or ET.fromstring(text)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "nested-quantifier-redos",
                    "regex-compiled-inside-loop",
                    "dynamic-regex-without-escape",
                    "unsafe-yaml-load",
                    "unsafe-xml-entity-parser",
                },
            )

            good = tpath / "good_parser.py"
            good.write_text(
                "import re, yaml\n"
                "SAFE_SLUG_RE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')\n"
                "def search_items(q, text):\n"
                "    if len(q) > 64 or len(text) > 4096:\n"
                "        raise ValueError('bounded')\n"
                "    return re.search(re.escape(q), text), yaml.safe_load(text)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(good))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

    def test_audit_browser_storage_flags_tokens_quotas_and_idb(self) -> None:
        script = SKILL_PATHS["browser-storage-and-offline-sync"] / "scripts" / "audit_browser_storage.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_store.ts"
            bad.write_text(
                "export function boot() {\n"
                "  localStorage.setItem('auth_token', 'abc');\n"
                "  const prefs = JSON.parse(localStorage.getItem('prefs') || '{}');\n"
                "  const req = indexedDB.open('offline-db');\n"
                "  return { prefs, req };\n"
                "}\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "token-in-web-storage",
                    "unguarded-storage-write",
                    "unguarded-storage-json-parse",
                    "idb-missing-explicit-version",
                    "idb-missing-versionchange-close",
                },
            )

            good = tpath / "good_store.ts"
            good.write_text(
                "export function boot() {\n"
                "  let prefs = {};\n"
                "  try {\n"
                "    const raw = localStorage.getItem('prefs_v1');\n"
                "    if (raw) prefs = JSON.parse(localStorage.getItem('prefs_v1') || '{}');\n"
                "    localStorage.setItem('ui_theme', 'dark');\n"
                "  } catch {\n"
                "    prefs = {};\n"
                "  }\n"
                "  const req = indexedDB.open('offline-db', 2);\n"
                "  req.onsuccess = () => { req.result.onversionchange = () => req.result.close(); };\n"
                "  return prefs;\n"
                "}\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(good))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

    def test_audit_fixtures_and_pii_flags_leaks_and_passes_clean(self) -> None:
        script = SKILL_PATHS["synthetic-fixtures-and-pii-scrubbing"] / "scripts" / "audit_fixtures_and_pii.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            scrubber = tpath / "anonymize_users.py"
            scrubber.write_text(
                "import hashlib\n"
                "def scrub_email(email: str) -> str:\n"
                "    return hashlib.sha256(email.encode()).hexdigest()\n"
                "def seed_default():\n"
                "    return 'tester@gmail.com'\n",
                encoding="utf-8",
            )
            seed_json = tpath / "users_seed.json"
            fake_prefix = "sk" + "_live_" + "9876543210ABCDEFGH"
            seed_json.write_text(
                json.dumps([{"email": "real.user@company.io", "ssn": "123-45-6789", "key": fake_prefix}]),
                encoding="utf-8",
            )
            code, data = _run_json(script, str(tpath))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "unsalted-pii-hash",
                    "non-rfc2606-fixture-domain",
                    "live-credential-in-fixture",
                    "pii-in-fixture-or-seed",
                },
            )

            clean_dir = tpath / "clean"
            clean_dir.mkdir()
            (clean_dir / "anonymize_users.py").write_text(
                "import hmac\n"
                "def scrub_email(pepper: bytes, email: str) -> str:\n"
                "    return hmac.new(pepper, email.strip().lower().encode(), 'sha256').hexdigest()[:16]\n"
                "def seed_default(i: int) -> str:\n"
                "    return f'user-{i}@example.com'\n",
                encoding="utf-8",
            )
            (clean_dir / "users_seed.json").write_text(
                json.dumps([{"email": "user-1@example.com", "ssn": "900-00-0001"}]),
                encoding="utf-8",
            )
            code, data = _run_json(script, str(clean_dir))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])


if __name__ == "__main__":
    unittest.main()
