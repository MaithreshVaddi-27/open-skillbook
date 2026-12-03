#!/usr/bin/env python3
"""Automated verification tests for the 4 cross-field master skills added in v1.6.0."""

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

TIER7_SKILLS = [
    "interface-craft-and-hig",
    "applied-cryptography-and-key-hygiene",
    "cloud-finops-and-cost-guardrails",
    "numerical-stability-and-scientific-computing",
]


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode, json.loads(res.stdout)


class Tier7MasterSkillsTests(unittest.TestCase):
    def test_validator_and_catalog_reach_52_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertEqual(len(SKILL_PATHS), 52)
        for name in TIER7_SKILLS:
            self.assertIn(name, SKILL_PATHS)
            self.assertRegex(res.stdout, rf"PASS:\s+(?:ui-ux|security|engineering)/{name}\b")

    def test_portability_compactness_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING", "{baseDir}"]
        for name in TIER7_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 160, f"{name} SKILL.md exceeds 160 lines")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_audit_interface_craft_flags_vh_motion_glass_and_swiftui(self) -> None:
        script = SKILL_PATHS["interface-craft-and-hig"] / "scripts" / "audit_interface_craft.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad_css = tpath / "bad.css"
            bad_css.write_text(
                ".hero { min-height: 100vh; backdrop-filter: blur(12px); transition: height 200ms; }\n"
                "@keyframes pulse { from { opacity: 0.4; } to { opacity: 1; } }\n",
                encoding="utf-8",
            )
            bad_swift = tpath / "BadSheet.swift"
            bad_swift.write_text(
                "Button(action: close) {\n"
                "  Image(systemName: \"xmark\").frame(width: 24, height: 24)\n"
                "}\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(tpath))
            self.assertEqual(code, 0)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "viewport-100vh-trap",
                    "layout-thrashing-transition",
                    "keyframe-missing-reduced-motion",
                    "backdrop-without-transparency-guard",
                    "swiftui-undersized-tap-target",
                },
            )

            clean_dir = tpath / "clean"
            clean_dir.mkdir()
            (clean_dir / "good.css").write_text(
                ".hero { min-height: 100svh; backdrop-filter: blur(12px); transition: transform 150ms ease-out; }\n"
                "@keyframes pulse { from { opacity: 0.4; } to { opacity: 1; } }\n"
                "@media (prefers-reduced-motion: reduce) { .hero { animation: none; transition: none; } }\n"
                "@media (prefers-reduced-transparency: reduce) { .hero { backdrop-filter: none; } }\n",
                encoding="utf-8",
            )
            (clean_dir / "GoodSheet.swift").write_text(
                "Button(action: close) {\n"
                "  Image(systemName: \"xmark\").frame(width: 44, height: 44).contentShape(Rectangle())\n"
                "}\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(clean_dir))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

    def test_audit_crypto_usage_flags_ecb_timing_rng_and_passes_clean(self) -> None:
        script = SKILL_PATHS["applied-cryptography-and-key-hygiene"] / "scripts" / "audit_crypto_usage.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_crypto.py"
            bad.write_text(
                "import hashlib, random\n"
                "def hash_password(pwd: str) -> str:\n"
                "    return hashlib.sha256(pwd.encode()).hexdigest()\n"
                "def make_reset_token() -> str:\n"
                "    return ''.join(random.choices('abcd', k=8))\n"
                "def verify_webhook(webhook_sig: str, expected_sig: str) -> bool:\n"
                "    return webhook_sig == expected_sig\n"
                "def encrypt(AES, key, pt):\n"
                "    return AES.new(key, AES.MODE_GCM, nonce=b'000000000000')\n"
                "def legacy(DES, key):\n"
                "    return DES.new(key, AES.MODE_ECB)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "weak-password-hash",
                    "non-csprng-security-token",
                    "non-constant-time-secret-compare",
                    "static-crypto-nonce",
                    "insecure-cipher-algorithm",
                    "insecure-cipher-mode",
                },
            )

            good = tpath / "good_crypto.py"
            good.write_text(
                "import hashlib, hmac, secrets, os\n"
                "def hash_password(pwd: str) -> bytes:\n"
                "    return hashlib.scrypt(pwd.encode(), salt=os.urandom(16), n=16384, r=8, p=1)\n"
                "def make_reset_token() -> str:\n"
                "    return secrets.token_urlsafe(32)\n"
                "def verify_webhook(webhook_sig: str, expected_sig: str) -> bool:\n"
                "    return hmac.compare_digest(webhook_sig.encode(), expected_sig.encode())\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(good))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

    def test_audit_finops_iac_flags_cost_traps_and_passes_clean(self) -> None:
        script = SKILL_PATHS["cloud-finops-and-cost-guardrails"] / "scripts" / "audit_finops_iac.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad_tf = tpath / "infra.tf"
            bad_tf.write_text(
                'provider "aws" {\n  region = "us-east-1"\n}\n'
                'resource "aws_nat_gateway" "nat" {\n  allocation_id = "eipalloc-1"\n}\n'
                'resource "aws_s3_bucket" "data" {\n  bucket = "app-data"\n}\n'
                'resource "aws_cloudwatch_log_group" "logs" {\n  name = "/app"\n}\n'
                'resource "aws_ebs_volume" "disk" {\n  type = "gp2"\n}\n'
                'resource "aws_autoscaling_group" "web" {\n  min_size = 2\n}\n',
                encoding="utf-8",
            )
            code, data = _run_json(script, str(tpath))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "aws-provider-missing-default-tags",
                    "nat-gateway-missing-vpc-endpoints",
                    "s3-missing-lifecycle-or-abort-multipart",
                    "cloudwatch-infinite-log-retention",
                    "ebs-legacy-gp2-volume",
                    "unbounded-autoscaling-max",
                },
            )

            clean_dir = tpath / "clean"
            clean_dir.mkdir()
            (clean_dir / "infra.tf").write_text(
                'provider "aws" {\n  region = "us-east-1"\n  default_tags { tags = { env = "prod" } }\n}\n'
                'resource "aws_nat_gateway" "nat" {\n  allocation_id = "eipalloc-1"\n}\n'
                'resource "aws_vpc_endpoint" "s3" {\n  service_name = "com.amazonaws.us-east-1.s3"\n}\n'
                'resource "aws_s3_bucket" "data" {\n  bucket = "app-data"\n}\n'
                'resource "aws_s3_bucket_lifecycle_configuration" "data" {\n'
                '  bucket = aws_s3_bucket.data.id\n'
                '  rule { id = "abort"; abort_incomplete_multipart_upload { days_after_initiation = 7 } }\n'
                '}\n'
                'resource "aws_cloudwatch_log_group" "logs" {\n  name = "/app"\n  retention_in_days = 30\n}\n'
                'resource "aws_ebs_volume" "disk" {\n  type = "gp3"\n}\n'
                'resource "aws_autoscaling_group" "web" {\n  min_size = 2\n  max_size = 10\n}\n',
                encoding="utf-8",
            )
            code, data = _run_json(script, str(clean_dir))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])

    def test_audit_numerical_hazards_flags_unstable_math_and_passes_clean(self) -> None:
        script = SKILL_PATHS["numerical-stability-and-scientific-computing"] / "scripts" / "audit_numerical_hazards.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_math.py"
            bad.write_text(
                "import math, random\n"
                "def score(xs, val):\n"
                "    random.seed(42)\n"
                "    if val == 0.85:\n"
                "        return math.exp(val) - 1\n"
                "    return math.log(sum(math.exp(x) for x in xs)) + math.log(1 + val)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "global-rng-mutation",
                    "float-direct-equality",
                    "catastrophic-cancellation-expm1-log1p",
                    "naive-log-sum-exp",
                },
            )

            good = tpath / "good_math.py"
            good.write_text(
                "import math, random\n"
                "def score(xs, val, seed=42):\n"
                "    rng = random.Random(seed)\n"
                "    if math.isclose(val, 0.85, rel_tol=1e-9, abs_tol=1e-12):\n"
                "        return math.expm1(val) + rng.random()\n"
                "    m = max(xs)\n"
                "    return (m + math.log(sum(math.exp(x - m) for x in xs))) + math.log1p(val)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(good))
            self.assertEqual(code, 0)
            self.assertEqual(data["findings"], [])


if __name__ == "__main__":
    unittest.main()
