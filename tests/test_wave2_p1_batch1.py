#!/usr/bin/env python3
"""Tests for Phase 5 Wave 2 P1 Batch 1 skills (#6-#9)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "skills/security/protocol-state-confusion-and-auth-proofs/scripts/check_protocol_trace.py"
LOCKS = ROOT / "skills/engineering/lockfree-memory-ordering-and-deadlock-proofs/scripts/check_lock_graph.py"
TRAIN = ROOT / "skills/engineering/ml-training-dynamics-and-silent-divergence/scripts/audit_training_logs.py"
SOLVER = ROOT / "skills/engineering/scientific-solver-verification-and-uq/scripts/verify_convergence.py"


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, check=False)


class TestProtocolStateConfusion(unittest.TestCase):
    def test_flags_mixup_pkce_replay_and_xsw(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tr = Path(td) / "trace.json"
            tr.write_text(json.dumps({
                "protocol": "oauth2",
                "multi_as": True,
                "messages": [{
                    "step": 1, "sender": "as", "receiver": "client", "kind": "auth_callback",
                    "state_changing": True, "fields": {"code": "x"},
                    "parsed_fields": ["code", "role"], "signature_scope": ["code"],
                }],
            }), encoding="utf-8")
            res = _run([str(PROTO), "trace", str(tr), "--json"])
            self.assertEqual(res.returncode, 1)
            rules = {f["rule"] for f in json.loads(res.stdout)["findings"]}
            self.assertIn("oauth-missing-issuer-check", rules)
            self.assertIn("oauth-missing-pkce", rules)
            self.assertIn("signature-scope-mismatch", rules)

            handler = Path(td) / "saml.py"
            handler.write_text("name_id = doc.getElementsByTagName('NameID')[0]\n", encoding="utf-8")
            h_res = _run([str(PROTO), "audit-handlers", str(handler), "--json"])
            self.assertEqual(h_res.returncode, 1)
            self.assertIn("saml-xsw-dom-lookup", {f["rule"] for f in json.loads(h_res.stdout)["findings"]})

    def test_clean_trace_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tr = Path(td) / "ok.json"
            tr.write_text(json.dumps({
                "protocol": "oauth2", "multi_as": True,
                "messages": [{
                    "step": 1, "sender": "as", "receiver": "client", "kind": "auth_callback",
                    "state_changing": True,
                    "fields": {"iss": "https://as.example", "pkce": True, "state": "s1", "purpose": "login", "nonce": "n1", "aud": "c1"},
                    "parsed_fields": ["iss", "state"], "signature_scope": ["iss", "state"],
                }],
            }), encoding="utf-8")
            res = _run([str(PROTO), "trace", str(tr), "--json"])
            self.assertEqual(res.returncode, 0, res.stderr)


class TestLockfreeAndDeadlocks(unittest.TestCase):
    def test_detects_3lock_cycle_relaxed_publish_aba_and_go_defer(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            lg = Path(td) / "locks.json"
            lg.write_text(json.dumps({"edges": [["A", "B"], ["B", "C"], ["C", "A"]]}), encoding="utf-8")
            r1 = _run([str(LOCKS), "locks", str(lg), "--json"])
            self.assertEqual(r1.returncode, 1)
            self.assertIn("deadlock-cycle", {f["rule"] for f in json.loads(r1.stdout)["findings"]})

            ord_p = Path(td) / "litmus.json"
            ord_p.write_text(json.dumps({
                "pattern": "store-buffer",
                "operations": [
                    {"thread": "T1", "op": "store", "var": "ready", "ordering": "relaxed", "non_atomic_payload": True},
                    {"thread": "T2", "op": "load", "var": "ready", "ordering": "relaxed", "non_atomic_payload": True},
                    {"thread": "T1", "op": "cas", "var": "head", "aba_protected": False},
                ],
            }), encoding="utf-8")
            r2 = _run([str(LOCKS), "orderings", str(ord_p), "--json"])
            self.assertEqual(r2.returncode, 1)
            rules = {f["rule"] for f in json.loads(r2.stdout)["findings"]}
            self.assertIn("missing-release-ordering", rules)
            self.assertIn("missing-acquire-ordering", rules)
            self.assertIn("cas-aba-risk", rules)
            self.assertIn("store-buffer-needs-seq-cst", rules)

            go_f = Path(td) / "worker.go"
            go_f.write_text("func f() {\n  for i := 0; i < 3; i++ {\n    mu.Lock()\n    defer mu.Unlock()\n  }\n}\n", encoding="utf-8")
            r3 = _run([str(LOCKS), "audit-source", str(go_f), "--json"])
            self.assertEqual(r3.returncode, 1)
            self.assertIn("go-defer-unlock-in-loop", {f["rule"] for f in json.loads(r3.stdout)["findings"]})


class TestMlTrainingDynamics(unittest.TestCase):
    def test_flags_nan_spike_divergence_and_missing_zero_grad(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            csv_p = Path(td) / "metrics.csv"
            csv_p.write_text(
                "step,train_loss,val_loss,grad_norm\n"
                "0,1.0,1.0,1.0\n1,0.9,1.0,1.0\n2,0.8,1.0,1.0\n3,0.7,1.0,1.0\n4,0.6,1.0,1.0\n5,5.0,1.1,120.0\n6,0.5,1.2,1.0\n7,0.4,1.3,1.0\n8,nan,1.4,1.0\n",
                encoding="utf-8",
            )
            r1 = _run([str(TRAIN), "logs", str(csv_p), "--json"])
            self.assertEqual(r1.returncode, 1)
            rules = {f["rule"] for f in json.loads(r1.stdout)["findings"]}
            self.assertIn("nan-or-inf-loss", rules)
            self.assertIn("loss-spike", rules)
            self.assertIn("exploding-grad-norm", rules)
            self.assertIn("grad-norm-saturation", rules)
            self.assertIn("train-val-divergence", rules)

            py_p = Path(td) / "train.py"
            py_p.write_text(
                "def run(model, opt, loss):\n"
                "    loss.backward()\n"
                "    opt.step()\n"
                "    model.eval()\n",
                encoding="utf-8",
            )
            r2 = _run([str(TRAIN), "audit-code", str(py_p), "--json"])
            self.assertEqual(r2.returncode, 1)
            crules = {f["rule"] for f in json.loads(r2.stdout)["findings"]}
            self.assertIn("missing-zero-grad", crules)
            self.assertIn("eval-without-no-grad", crules)


class TestScientificSolverVerification(unittest.TestCase):
    def test_convergence_stability_and_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            conv = Path(td) / "conv.json"
            conv.write_text(json.dumps({"solutions": [1.4, 1.1, 1.025], "expected_order": 2.0, "refinement_ratio": 2.0}), encoding="utf-8")
            r_ok = _run([str(SOLVER), "convergence", str(conv), "--json"])
            self.assertEqual(r_ok.returncode, 0, r_ok.stderr)
            self.assertAlmostEqual(json.loads(r_ok.stdout)["summary"]["observed_order"], 2.0, places=2)

            stab = Path(td) / "stab.json"
            stab.write_text(json.dumps({
                "scheme": "explicit", "dimensions": 1, "dt": 0.1, "dx": 0.1,
                "velocity": 2.0, "diffusivity": 0.1, "eigenvalues": [-1000.0, -1.0],
                "hamiltonian": True, "long_horizon": True, "symplectic": False,
            }), encoding="utf-8")
            r_s = _run([str(SOLVER), "stability", str(stab), "--json"])
            self.assertEqual(r_s.returncode, 1)
            srules = {f["rule"] for f in json.loads(r_s.stdout)["findings"]}
            self.assertIn("cfl-violation", srules)
            self.assertIn("fourier-stability-violation", srules)
            self.assertIn("stiff-ode-explicit-scheme", srules)
            self.assertIn("non-symplectic-hamiltonian", srules)

            dim_bad = Path(td) / "dim.json"
            dim_bad.write_text(json.dumps({"lhs": {"M": 1, "L": 2, "T": -2}, "rhs_terms": [{"name": "mc", "M": 1, "L": 1, "T": -1}]}), encoding="utf-8")
            r_d = _run([str(SOLVER), "dimensions", str(dim_bad), "--json"])
            self.assertEqual(r_d.returncode, 1)
            self.assertIn("dimensional-mismatch", {f["rule"] for f in json.loads(r_d.stdout)["findings"]})


if __name__ == "__main__":
    unittest.main()
