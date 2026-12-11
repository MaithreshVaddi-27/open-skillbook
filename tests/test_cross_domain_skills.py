#!/usr/bin/env python3
"""Automated verification tests for cross-domain RAG, DB, AI-security, resilience, and SLO skills."""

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

CROSS_DOMAIN_SKILLS = [
    "rag-and-retrieval-architect",
    "database-and-migration-safety",
    "ai-agent-and-llm-security",
    "resilient-backend-workflows",
    "observability-and-slo-engineering",
]

EVAL_RETRIEVAL = SKILL_PATHS["rag-and-retrieval-architect"] / "scripts" / "eval_retrieval.py"
LINT_MIGRATIONS = SKILL_PATHS["database-and-migration-safety"] / "scripts" / "lint_migrations.py"
AUDIT_AGENT = SKILL_PATHS["ai-agent-and-llm-security"] / "scripts" / "audit_agent_surface.py"
CHECK_TELEMETRY = SKILL_PATHS["observability-and-slo-engineering"] / "scripts" / "check_telemetry.py"


class CrossDomainSkillsTests(unittest.TestCase):
    def test_validator_passes_all_skills_including_new_five(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        for name in CROSS_DOMAIN_SKILLS:
            self.assertRegex(res.stdout, rf"PASS:\s+(?:[a-z-]+/)?{name}\b")

    def test_portability_line_budget_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in CROSS_DOMAIN_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 100, f"{name} SKILL.md exceeds compact target")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_eval_retrieval_metrics_and_tenant_leak_detection(self) -> None:
        fixture = SKILL_PATHS["rag-and-retrieval-architect"] / "assets" / "retrieval-eval.example.json"
        clean = subprocess.run(
            [sys.executable, str(EVAL_RETRIEVAL), "--eval", str(fixture), "--k", "5", "--min-recall", "0.9", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        metrics = json.loads(clean.stdout)["retrieval"]
        self.assertEqual(metrics["recall_at_k"], 1.0)
        self.assertEqual(metrics["tenant_leak_count"], 0)

        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad_eval = tpath / "bad_eval.json"
            bad_eval.write_text(
                json.dumps({
                    "queries": [{
                        "id": "q-leak",
                        "tenant_id": "acme",
                        "relevant_ids": ["d1"],
                        "retrieved_ids": ["d2", "d1"],
                        "retrieved_tenants": ["other-org", "acme"],
                    }]
                }),
                encoding="utf-8",
            )
            chunks = tpath / "chunks.jsonl"
            chunks.write_text(
                json.dumps({"chunk_id": "c1", "text": "Short", "doc_id": "d1"}) + "\n"
                + json.dumps({"chunk_id": "c2", "text": "Enough context text without tenant", "doc_id": "d2"}) + "\n",
                encoding="utf-8",
            )
            res = subprocess.run(
                [sys.executable, str(EVAL_RETRIEVAL), "--eval", str(bad_eval), "--corpus", str(chunks), "--require-tenant", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["retrieval"]["tenant_leak_count"], 1)
            rules = {f["rule"] for f in payload["corpus"]["findings"]}
            self.assertIn("missing-tenant-acl", rules)

    def test_lint_migrations_detects_lock_hazards_and_ignores_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            (tpath / "001_bad.sql").write_text(
                "-- DROP TABLE only_in_comment;\n"
                "ALTER TABLE orders ADD COLUMN region TEXT NOT NULL;\n"
                "CREATE INDEX idx_orders_region ON orders (region);\n",
                encoding="utf-8",
            )
            bad = subprocess.run([sys.executable, str(LINT_MIGRATIONS), str(tpath), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(bad.returncode, 1)
            rules = {f["rule"] for f in json.loads(bad.stdout)["findings"]}
            self.assertIn("not-null-without-default", rules)
            self.assertIn("blocking-create-index", rules)
            self.assertNotIn("destructive-drop", rules)

            safe = tpath / "002_safe.sql"
            safe.write_text(
                "ALTER TABLE orders ADD COLUMN region TEXT;\n"
                "CREATE INDEX CONCURRENTLY idx_orders_region ON orders (region);\n",
                encoding="utf-8",
            )
            ok = subprocess.run([sys.executable, str(LINT_MIGRATIONS), str(safe), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_audit_agent_surface_detects_unsafe_sinks_and_passes_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad_py = tpath / "tool.py"
            bad_py.write_text(
                "import subprocess\n"
                "def run_tool(arg):\n"
                "    return subprocess.run(arg, shell=True)\n"
                "while True:\n"
                "    call_model()\n",
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(AUDIT_AGENT), str(bad_py), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("shell-exec-sink", rules)
            self.assertIn("unbounded-agent-loop", rules)

            good_py = tpath / "safe_tool.py"
            good_py.write_text(
                "def run_agent(max_steps=5):\n"
                "    for _ in range(max_steps):\n"
                "        pass\n",
                encoding="utf-8",
            )
            ok = subprocess.run([sys.executable, str(AUDIT_AGENT), str(good_py), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

    def test_check_telemetry_flags_sensitive_logs_and_unbounded_labels(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "obs.py"
            bad.write_text(
                "HTTP_REQ = Counter('http_req', 'reqs', ['route_template', 'user_id'])\n"
                "def handle(request):\n"
                "    logger.info('debug', extra={'headers': request.headers})\n",
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(CHECK_TELEMETRY), str(bad), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("sensitive-log-field", rules)
            self.assertIn("high-cardinality-metric-label", rules)

            good = tpath / "obs_ok.py"
            good.write_text(
                "HTTP_REQ = Counter('http_req', 'reqs', ['route_template', 'status_class'])\n"
                "def handle(trace_id):\n"
                "    logger.info('handled', extra={'trace_id': trace_id})\n",
                encoding="utf-8",
            )
            ok = subprocess.run([sys.executable, str(CHECK_TELEMETRY), str(good), "--json"], capture_output=True, text=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)


if __name__ == "__main__":
    unittest.main()
