#!/usr/bin/env python3
"""Regression tests for Phase 2 AST/semantic upgrades across core skill auditors."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode, json.loads(res.stdout)


class Phase2UpgradeTests(unittest.TestCase):
    def test_diff_wire_contracts_resolves_refs_items_params_and_cycles(self) -> None:
        script = SKILLS / "engineering/api-and-schema-evolution/scripts/diff_wire_contracts.py"
        v1 = ROOT / "evals/tasks/api-and-schema-evolution/openapi-ref-rename/workspace/openapi_v1.json"
        v2 = ROOT / "evals/tasks/api-and-schema-evolution/openapi-ref-rename/workspace/openapi_v2.json"
        code, data = _run_json(script, str(v1), str(v2))
        self.assertEqual(code, 1)
        rules = {f["rule"] for f in data["findings"]}
        self.assertTrue({"newly-required-field", "property-removed", "enum-values-removed"}.issubset(rules), data)

        # Recursive self-$ref + parameter required bump must not recurse infinitely
        with tempfile.TemporaryDirectory() as tmp:
            old_p = Path(tmp) / "old.json"
            new_p = Path(tmp) / "new.json"
            old_spec = {
                "openapi": "3.0.3",
                "paths": {
                    "/items": {
                        "get": {
                            "parameters": [{"name": "limit", "in": "query", "required": False, "schema": {"type": "integer"}}],
                            "responses": {"200": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Node"}}}}},
                        }
                    }
                },
                "components": {"schemas": {"Node": {"type": "object", "properties": {"next": {"$ref": "#/components/schemas/Node"}, "vals": {"type": "array", "items": {"type": "string"}}}}}},
            }
            new_spec = {
                "openapi": "3.0.3",
                "paths": {
                    "/items": {
                        "get": {
                            "parameters": [{"name": "limit", "in": "query", "required": True, "schema": {"type": "integer"}}],
                            "responses": {"200": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Node"}}}}},
                        }
                    }
                },
                "components": {"schemas": {"Node": {"type": "object", "properties": {"next": {"$ref": "#/components/schemas/Node"}, "vals": {"type": "array", "items": {"type": "integer"}}}}}},
            }
            old_p.write_text(json.dumps(old_spec), encoding="utf-8")
            new_p.write_text(json.dumps(new_spec), encoding="utf-8")
            code, data = _run_json(script, str(old_p), str(new_p))
            self.assertEqual(code, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertIn("parameter-became-required", rules)
            self.assertIn("schema-type-changed", rules)

    def test_audit_resilient_fixes_retrieve_false_pos_and_scopes_guards(self) -> None:
        script = SKILLS / "backend/resilient-backend-workflows/scripts/audit_resilient.py"
        with tempfile.TemporaryDirectory() as tmp:
            clean = Path(tmp) / "retrieve_helper.py"
            clean.write_text(
                "import time\n"
                "def retrieve_items():\n"
                "    time.sleep(0.1)\n"
                "    return ['ok']\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(clean))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

            mixed = Path(tmp) / "mixed.py"
            mixed.write_text(
                "def good_pub(q, msg):\n"
                "    q.publish(msg, idempotency_key=msg['id'])\n"
                "def bad_pub(q, msg):\n"
                "    q.publish(msg)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(mixed))
            self.assertEqual(code, 0)
            self.assertEqual([f["rule"] for f in data["findings"]], ["publish-without-idempotency-guard"])
            self.assertTrue(data["findings"][0]["location"].endswith(":4"))

    def test_audit_crypto_catches_annassign_positional_const_nonce_and_reversed_js(self) -> None:
        script = SKILLS / "security/applied-cryptography-and-key-hygiene/scripts/audit_crypto_usage.py"
        with tempfile.TemporaryDirectory() as tmp:
            py = Path(tmp) / "crypto_gaps.py"
            py.write_text(
                "import random\n"
                "STATIC_NONCE = b'123456789012'\n"
                "def gen():\n"
                "    token: str = ''.join(random.choices('ab', k=16))\n"
                "    return token\n"
                "def enc_pos(AES, key):\n"
                "    return AES.new(key, AES.MODE_GCM, STATIC_NONCE)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(py))
            self.assertEqual(code, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertIn("non-csprng-security-token", rules)
            self.assertIn("static-crypto-nonce", rules)

            js = Path(tmp) / "verify.js"
            js.write_text("function check(input, expectedSig) { return input === expectedSig; }\n", encoding="utf-8")
            code, data = _run_json(script, str(js))
            self.assertEqual(code, 1)
            self.assertEqual([f["rule"] for f in data["findings"]], ["non-constant-time-secret-compare"])

    def test_audit_numerical_tracks_float32_variable_assignments(self) -> None:
        script = SKILLS / "engineering/numerical-stability-and-scientific-computing/scripts/audit_numerical_hazards.py"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "reduce.py"
            p.write_text(
                "import numpy as np\n"
                "def avg(raw):\n"
                "    arr = raw.astype(np.float32)\n"
                "    return arr.sum()\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(p))
            self.assertEqual(code, 1)
            self.assertEqual([f["rule"] for f in data["findings"]], ["float32-untyped-accumulation"])

    def test_check_money_safety_skips_generic_stats_total_but_flags_billing_total(self) -> None:
        script = SKILLS / "backend/payments-ledger-and-billing-safety/scripts/check_money_safety.py"
        with tempfile.TemporaryDirectory() as tmp:
            stats_py = Path(tmp) / "stats.py"
            stats_py.write_text("def wilson(ok, total):\n    return ok / (2.0 * total)\n", encoding="utf-8")
            code, data = _run_json(script, str(stats_py))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

            bill_py = Path(tmp) / "checkout.py"
            bill_py.write_text("def invoice_sum(total):\n    return total * 1.08\n", encoding="utf-8")
            code, data = _run_json(script, str(bill_py))
            self.assertEqual(code, 1)
            self.assertEqual([f["rule"] for f in data["findings"]], ["float-currency-arithmetic"])

    def test_lint_migrations_flags_concurrently_inside_transaction(self) -> None:
        script = SKILLS / "backend/database-and-migration-safety/scripts/lint_migrations.py"
        with tempfile.TemporaryDirectory() as tmp:
            sql = Path(tmp) / "001_bad.sql"
            sql.write_text("BEGIN;\nCREATE INDEX CONCURRENTLY idx_orders ON orders(id);\nCOMMIT;\n", encoding="utf-8")
            code, data = _run_json(script, str(sql))
            self.assertEqual(code, 1)
            self.assertIn("concurrently-in-transaction", {f["rule"] for f in data["findings"]})

    def test_audit_state_machines_extracts_python_dict_tables(self) -> None:
        script = SKILLS / "engineering/state-machines-and-transition-invariants/scripts/audit_state_machines.py"
        with tempfile.TemporaryDirectory() as tmp:
            py = Path(tmp) / "orders.py"
            py.write_text(
                "ALLOWED_TRANSITIONS = {\n"
                "    'draft': ['paid'],\n"
                "    'paid': [],\n"
                "    'orphan': ['paid'],\n"
                "}\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(py))
            self.assertEqual(code, 1)
            self.assertIn("unreachable-state", {f["rule"] for f in data["findings"]})


if __name__ == "__main__":
    unittest.main()
