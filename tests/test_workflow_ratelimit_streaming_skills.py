#!/usr/bin/env python3
"""Automated verification tests for the 3 high-ROI skills added in v1.4.0."""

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

TIER5_SKILLS = [
    "state-machines-and-transition-invariants",
    "rate-limiting-and-quota-metering",
    "streaming-etl-and-memory-bounds",
]


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode, json.loads(res.stdout)


class Tier5HighRoiSkillsTests(unittest.TestCase):
    def test_validator_and_catalog_reach_45_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertGreaterEqual(len(SKILL_PATHS), 45)
        for name in TIER5_SKILLS:
            self.assertIn(name, SKILL_PATHS)
            self.assertRegex(res.stdout, rf"PASS:\s+(?:engineering|backend)/{name}\b")

    def test_portability_compactness_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in TIER5_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 100, f"{name} SKILL.md exceeds 100 lines")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_audit_state_machines_graph_and_boolean_soup(self) -> None:
        script = SKILL_PATHS["state-machines-and-transition-invariants"] / "scripts" / "audit_state_machines.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad_table = tpath / "bad_transitions.json"
            bad_table.write_text(
                json.dumps(
                    {
                        "initial": "draft",
                        "terminal": ["done"],
                        "transitions": {
                            "draft": ["running"],
                            "running": ["done"],
                            "paused": [],
                            "done": ["draft"],
                        },
                    }
                ),
                encoding="utf-8",
            )
            bad_code = tpath / "bad.py"
            bad_code.write_text(
                "class Order:\n"
                "    is_paid = False\n"
                "    is_cancelled = False\n"
                "    is_refunded = False\n"
                "def ship(order):\n"
                "    order.status = 'shipped'\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad_code), "--table", str(bad_table))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "unreachable-state",
                    "non-terminal-dead-end-state",
                    "terminal-state-has-outgoing-edge",
                    "boolean-status-flag-soup",
                    "unguarded-status-mutation",
                },
            )

            good_table = tpath / "good_transitions.json"
            good_table.write_text(
                json.dumps(
                    {
                        "initial": "draft",
                        "terminal": ["done", "cancelled"],
                        "transitions": {
                            "draft": ["running", "cancelled"],
                            "running": ["done", "cancelled"],
                            "done": [],
                            "cancelled": [],
                        },
                    }
                ),
                encoding="utf-8",
            )
            good_code = tpath / "good.py"
            good_code.write_text(
                "ALLOWED_TRANSITIONS = {('draft', 'start'): 'running'}\n"
                "def start(order, expected_from='draft'):\n"
                "    # UPDATE orders SET status = 'running' WHERE status = expected_from\n"
                "    order.status = 'running'\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good_code), "--table", str(good_table))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_rate_limits_flags_spoof_race_and_passes_clean(self) -> None:
        script = SKILL_PATHS["rate-limiting-and-quota-metering"] / "scripts" / "audit_rate_limits.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "limiter.py"
            bad.write_text(
                "rate_limits = {}\n"
                "def check(req, account):\n"
                "    ip = req.headers.get('X-Forwarded-For', '').split(',')[0]\n"
                "    if rate_limits.get(ip, 0) > 10:\n"
                "        return Response(status_code=429)\n"
                "    if account.credits >= 1:\n"
                "        account.credits -= 1\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "per-process-in-memory-limiter",
                    "spoofable-xff-leftmost-ip",
                    "missing-retry-after-on-429",
                    "non-atomic-quota-check-then-deduct",
                },
            )

            good = tpath / "limiter_safe.py"
            good.write_text(
                "def check(req, db, tenant_id):\n"
                "    ip = trusted_proxy_client_ip(req)\n"
                "    if is_throttled(ip):\n"
                "        return Response(status_code=429, headers={'Retry-After': '30'})\n"
                "    # Atomic SQL reservation: WHERE credits >= 1\n"
                "    db.execute('UPDATE w SET credits = credits - 1 WHERE tenant_id = :t AND credits >= 1')\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_streaming_io_flags_oom_and_passes_streaming(self) -> None:
        script = SKILL_PATHS["streaming-etl-and-memory-bounds"] / "scripts" / "audit_streaming_io.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "etl_jobs.py"
            bad.write_text(
                "import csv, requests\n"
                "def import_users(path, cur, url):\n"
                "    raw = open(path).read()\n"
                "    rows = list(csv.DictReader(open(path)))\n"
                "    resp = requests.get(url, timeout=10)\n"
                "    return cur.fetchall()\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "unbounded-file-read-in-stream-handler",
                    "full-csv-list-materialization",
                    "http-pull-missing-stream-true",
                    "unbounded-fetchall-in-stream-handler",
                },
            )

            good = tpath / "etl_safe.py"
            good.write_text(
                "import csv, requests\n"
                "def import_users(path, cur, url):\n"
                "    with open(path, encoding='utf-8') as f:\n"
                "        for row in csv.DictReader(f):\n"
                "            yield row\n"
                "    with requests.get(url, stream=True, timeout=(5, 30)) as r:\n"
                "        for chunk in r.iter_content(65536):\n"
                "            yield chunk\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)


if __name__ == "__main__":
    unittest.main()
