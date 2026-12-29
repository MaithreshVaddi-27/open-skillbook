#!/usr/bin/env python3
"""Tests for Phase 5 Wave 2 P1 Batch 2 skills (#10-#13)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT_GRAPH = ROOT / "skills/rag/multi-agent-orchestration-and-failure-modes/scripts/audit_agent_graph.py"
EXPLAIN = ROOT / "skills/backend/sql-planner-dialect-and-cost-forensics/scripts/analyze_explain_plan.py"
RBAC = ROOT / "skills/security/k8s-rbac-graph-and-cloud-blast-radius/scripts/trace_rbac_escalation.py"
UNICODE_DIFF = ROOT / "skills/security/unicode-bidi-normalization-and-parser-differentials/scripts/audit_unicode_and_json_diffs.py"


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, check=False)


class TestMultiAgentOrchestration(unittest.TestCase):
    def test_flags_cycle_race_non_idempotent_and_81x_amp(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            gp = Path(td) / "graph.json"
            gp.write_text(json.dumps({
                "nodes": [
                    {"id": "sup", "retries": 3, "timeout_s": 30},
                    {"id": "plan", "retries": 3, "timeout_s": 30},
                    {"id": "coder_a", "retries": 3, "writes": ["src/api.py"], "side_effect": True, "idempotent": False},
                    {"id": "coder_b", "retries": 3, "writes": ["src/api.py"], "timeout_s": 30},
                ],
                "edges": [["sup", "plan"], ["plan", "coder_a"], ["coder_a", "coder_b"], ["coder_b", "sup"]],
                "parallel_groups": [["coder_a", "coder_b"]],
            }), encoding="utf-8")
            res = _run([str(AGENT_GRAPH), str(gp), "--json"])
            self.assertEqual(res.returncode, 1)
            data = json.loads(res.stdout)
            rules = {f["rule"] for f in data["findings"]}
            self.assertIn("orchestration-cycle-no-bound", rules)
            self.assertIn("parallel-write-race", rules)
            self.assertIn("non-idempotent-retried-side-effect", rules)
            self.assertIn("retry-amplification-blowup", rules)
            self.assertIn("missing-node-timeout", rules)
            self.assertEqual(data["summary"]["max_amplification"], 81)


class TestSqlExplainForensics(unittest.TestCase):
    def test_pg_json_and_sqlite_plan_findings(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pg = Path(td) / "pg.json"
            pg.write_text(json.dumps([{
                "Plan": {
                    "Node Type": "Sort",
                    "Actual Total Time": 500.0,
                    "Actual Loops": 1,
                    "Plan Rows": 100,
                    "Actual Rows": 100,
                    "Sort Space Type": "Disk",
                    "Temp Written Blocks": 4096,
                    "Plans": [
                        {
                            "Node Type": "Seq Scan",
                            "Relation Name": "orders",
                            "Actual Total Time": 200.0,
                            "Actual Loops": 1,
                            "Plan Rows": 1,
                            "Actual Rows": 400000,
                        },
                        {
                            "Node Type": "Index Only Scan",
                            "Relation Name": "users",
                            "Actual Total Time": 10.0,
                            "Actual Loops": 1,
                            "Plan Rows": 100,
                            "Actual Rows": 100,
                            "Heap Fetches": 50,
                        },
                    ],
                }
            }]), encoding="utf-8")
            res = _run([str(EXPLAIN), str(pg), "--json"])
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("cardinality-misestimation", rules)
            self.assertIn("temp-disk-spill", rules)
            self.assertIn("seq-scan-high-rows", rules)
            self.assertIn("index-only-heap-fetches", rules)

            sq = Path(td) / "sqlite.txt"
            sq.write_text("SCAN orders\nUSE TEMP B-TREE FOR ORDER BY\n", encoding="utf-8")
            r_sq = _run([str(EXPLAIN), str(sq), "--dialect", "sqlite", "--json"])
            self.assertEqual(r_sq.returncode, 1)
            srules = {f["rule"] for f in json.loads(r_sq.stdout)["findings"]}
            self.assertIn("sqlite-full-table-scan", srules)
            self.assertIn("sqlite-temp-btree", srules)


class TestRbacAndIamEscalation(unittest.TestCase):
    def test_k8s_and_iam_escalation_chains(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            k8s = Path(td) / "rbac.json"
            k8s.write_text(json.dumps({
                "items": [
                    {
                        "kind": "ClusterRole",
                        "metadata": {"name": "sneaky"},
                        "rules": [{"apiGroups": [""], "resources": ["users", "secrets"], "verbs": ["impersonate", "list"]}],
                    },
                    {
                        "kind": "ClusterRoleBinding",
                        "metadata": {"name": "bind-sneaky"},
                        "roleRef": {"name": "sneaky"},
                        "subjects": [{"kind": "ServiceAccount", "name": "ci"}],
                    },
                ]
            }), encoding="utf-8")
            r1 = _run([str(RBAC), "k8s", str(k8s), "--json"])
            self.assertEqual(r1.returncode, 1)
            krules = {f["rule"] for f in json.loads(r1.stdout)["findings"]}
            self.assertIn("k8s-escalation-verb", krules)
            self.assertIn("k8s-broad-secrets-read", krules)
            self.assertIn("k8s-admin-cluster-binding", krules)

            iam = Path(td) / "iam.json"
            iam.write_text(json.dumps({
                "Statement": [
                    {"Sid": "Trust", "Effect": "Allow", "Principal": "*", "Action": "sts:AssumeRole", "Resource": "*"},
                    {"Sid": "Pass", "Effect": "Allow", "Action": "iam:PassRole", "Resource": "*"},
                    {"Sid": "Fn", "Effect": "Allow", "Action": "lambda:CreateFunction", "Resource": "*"},
                ]
            }), encoding="utf-8")
            r2 = _run([str(RBAC), "iam", str(iam), "--json"])
            self.assertEqual(r2.returncode, 1)
            irules = {f["rule"] for f in json.loads(r2.stdout)["findings"]}
            self.assertIn("iam-trust-wildcard-principal", irules)
            self.assertIn("iam-passrole-2hop-escalation", irules)

            # Binding listed BEFORE Role + RoleBinding + apps/deployments workload create
            reversed_k8s = Path(td) / "rev_rbac.json"
            reversed_k8s.write_text(json.dumps({
                "items": [
                    {
                        "kind": "RoleBinding",
                        "metadata": {"name": "rb-first", "namespace": "prod"},
                        "roleRef": {"name": "late-role"},
                        "subjects": [{"kind": "ServiceAccount", "name": "dev"}],
                    },
                    {
                        "kind": "Role",
                        "metadata": {"name": "late-role"},
                        "rules": [
                            {"apiGroups": ["rbac.authorization.k8s.io"], "resources": ["roles"], "verbs": ["bind"]},
                            {"apiGroups": ["apps"], "resources": ["daemonsets"], "verbs": ["create"]},
                        ],
                    },
                ]
            }), encoding="utf-8")
            r_rev = _run([str(RBAC), "k8s", str(reversed_k8s), "--json"])
            self.assertEqual(r_rev.returncode, 1)
            rrules = {f["rule"] for f in json.loads(r_rev.stdout)["findings"]}
            self.assertIn("k8s-admin-role-binding", rrules)
            self.assertIn("k8s-workload-create-risk", rrules)

            # Explicit Deny neutralizes PassRole; scoped ARN PassRole downgrades to P2 (exit 0)
            denied_iam = Path(td) / "denied.json"
            denied_iam.write_text(json.dumps({
                "Statement": [
                    {"Sid": "AllowPass", "Effect": "Allow", "Action": "iam:PassRole", "Resource": "arn:aws:iam::123456789012:role/lambda-exec"},
                    {"Sid": "AllowFn", "Effect": "Allow", "Action": "lambda:CreateFunction", "Resource": "*"},
                ]
            }), encoding="utf-8")
            r_scoped = _run([str(RBAC), "iam", str(denied_iam), "--json"])
            self.assertEqual(r_scoped.returncode, 0, r_scoped.stdout + r_scoped.stderr)
            sfindings = json.loads(r_scoped.stdout)["findings"]
            self.assertEqual(sfindings[0]["severity"], "P2")

            denied_all = Path(td) / "denied_all.json"
            denied_all.write_text(json.dumps({
                "Statement": [
                    {"Sid": "AllowPass", "Effect": "Allow", "Action": "iam:PassRole", "Resource": "*"},
                    {"Sid": "AllowFn", "Effect": "Allow", "Action": "lambda:CreateFunction", "Resource": "*"},
                    {"Sid": "DenyPass", "Effect": "Deny", "Action": "iam:PassRole", "Resource": "*"},
                ]
            }), encoding="utf-8")
            r_den = _run([str(RBAC), "iam", str(denied_all), "--json"])
            self.assertEqual(r_den.returncode, 0, r_den.stdout + r_den.stderr)


class TestUnicodeAndParserDifferentials(unittest.TestCase):
    def test_bidi_dup_json_nfkc_and_url_spoof(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "bad.py"
            src.write_text("x = '\u202eadmin'\n", encoding="utf-8")
            r1 = _run([str(UNICODE_DIFF), "scan", str(src), "--json"])
            self.assertEqual(r1.returncode, 1)
            self.assertIn("trojan-source-bidi", {f["rule"] for f in json.loads(r1.stdout)["findings"]})

            js = Path(td) / "payload.json"
            js.write_text('{"role": "user", "role": "admin", "admin": false, "\uff41dmin": true}', encoding="utf-8")
            r2 = _run([str(UNICODE_DIFF), "check-json", str(js), "--json"])
            self.assertEqual(r2.returncode, 1)
            jrules = {f["rule"] for f in json.loads(r2.stdout)["findings"]}
            self.assertIn("json-duplicate-key", jrules)
            self.assertIn("nfkc-casefold-collision", jrules)

            r3 = _run([str(UNICODE_DIFF), "check-url", "https://trusted.example@evil.invalid/a\\b", "--json"])
            self.assertEqual(r3.returncode, 1)
            urules = {f["rule"] for f in json.loads(r3.stdout)["findings"]}
            self.assertIn("url-userinfo-spoof", urules)
            self.assertIn("url-backslash-differential", urules)


if __name__ == "__main__":
    unittest.main()
