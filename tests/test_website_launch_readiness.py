#!/usr/bin/env python3
"""Automated tests for skills/website-launch-readiness and repo validator."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "web" / "website-launch-readiness"
PROBE = SKILL_DIR / "scripts" / "preflight_probe.py"
VALIDATOR = ROOT / "scripts" / "validate_skills.py"

SPEC = importlib.util.spec_from_file_location("preflight_probe", PROBE)
assert SPEC and SPEC.loader
probe_mod = importlib.util.module_from_spec(SPEC)
sys.modules["preflight_probe"] = probe_mod
SPEC.loader.exec_module(probe_mod)


class WebsiteLaunchReadinessTests(unittest.TestCase):
    def test_repo_skill_validator_passes(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

    def test_all_25_domains_present_in_skill_md(self) -> None:
        text = (SKILL_DIR / "references" / "domain-audit-index.md").read_text(encoding="utf-8")
        for n in range(1, 26):
            self.assertRegex(text, rf"(?m)^\|\s*{n}\s*\|")

    def test_repo_probe_redacts_secrets_and_flags_blockers(self) -> None:
        fake_stripe = "sk_live_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            (tpath / "package.json").write_text('{"dependencies":{"next":"15.0.0"}}', encoding="utf-8")
            (tpath / ".env").write_text("TOP_SECRET_VALUE=should_never_be_printed\n", encoding="utf-8")
            (tpath / "app.js").write_text(f'const k = "{fake_stripe}";\n', encoding="utf-8")
            (tpath / "index.html").write_text(
                "<html><head><title>Create Next App</title><meta name='robots' content='noindex'></head>"
                "<body><img src='/a.png'></body></html>",
                encoding="utf-8",
            )
            res = subprocess.run(
                [sys.executable, str(PROBE), "--repo", str(tpath), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 1)
            self.assertNotIn(fake_stripe, res.stdout)
            self.assertNotIn("should_never_be_printed", res.stdout)
            self.assertIn("[REDACTED]", res.stdout)
            data = json.loads(res.stdout)
            self.assertIn("Next.js", data["stack"]["frameworks"])
            titles = {f["title"] for f in data["findings"]}
            self.assertIn("Environment file present in workspace", titles)
            self.assertIn("Exposed secret candidate (stripe-live-secret)", titles)
            self.assertIn("Production HTML contains noindex robots meta", titles)
            self.assertIn("1 <img> element(s) missing alt attribute", titles)

    def test_fetch_pins_validated_ip_against_dns_rebinding(self) -> None:
        import socket as _socket

        answers = iter([
            [(_socket.AF_INET, _socket.SOCK_STREAM, 6, "", ("93.184.216.34", 80))],  # validation passes
            [(_socket.AF_INET, _socket.SOCK_STREAM, 6, "", ("10.0.0.9", 80))],        # rebind attempt at connect
        ])
        connected: list[tuple] = []

        def fake_getaddrinfo(host, port, *args, **kwargs):
            return next(answers)

        def fake_create_connection(addr, timeout=None, **kwargs):
            connected.append(addr)
            raise OSError("abort-after-connect-check")

        with mock.patch.object(_socket, "getaddrinfo", fake_getaddrinfo), \
                mock.patch.object(_socket, "create_connection", fake_create_connection):
            result = probe_mod.fetch_url("http://example.com/", {"example.com"})
        # Factory must refuse the rebound private IP before connecting,
        # or connect only to the validated public IP -- never to 10.0.0.9.
        self.assertNotIn(("10.0.0.9", 80), connected)
        self.assertTrue("error" in result or connected == [("93.184.216.34", 80)])

    def test_ssrf_blocks_private_ip_without_allow_local(self) -> None:
        ok, err = probe_mod.validate_public_url("http://127.0.0.1:8080/", allow_local=False)
        self.assertFalse(ok)
        self.assertIn("Refusing non-public resolved IP address", err)

        ok_scheme, _ = probe_mod.validate_public_url("file:///etc/passwd", allow_local=True)
        self.assertFalse(ok_scheme)

    def test_live_url_audit_clean_and_failing_cases(self) -> None:
        clean_html = (
            "<!doctype html><html lang='en'><head>"
            "<meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>Acme Prod</title>"
            "<meta name='description' content='Production ready site.'>"
            "<meta property='og:title' content='Acme Prod'>"
            "<meta property='og:image' content='https://example.com/og.png'>"
            "<link rel='icon' href='/favicon.svg'>"
            "</head><body><a href='/about'>About</a>"
            "<img src='/hero.webp' alt='Hero' width='800' height='600'></body></html>"
        )
        clean_headers = {
            "strict-transport-security": "max-age=63072000",
            "content-security-policy": "default-src 'self'; frame-ancestors 'none'",
            "x-content-type-options": "nosniff",
            "referrer-policy": "strict-origin-when-cross-origin",
            "permissions-policy": "camera=()",
        }

        def fake_fetch(url: str, allowed_hosts: set[str], allow_local: bool = False, method: str = "GET") -> dict:
            if url.endswith("/robots.txt"):
                return {"status": 200, "url": url, "headers": {}, "body": "User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml\n"}
            if url.endswith("/sitemap.xml"):
                return {"status": 200, "url": url, "headers": {}, "body": "<?xml version='1.0'?><urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'><url><loc>https://example.com/</loc></url></urlset>"}
            if url.endswith("/__launch-readiness-404-probe__"):
                return {"status": 404, "url": url, "headers": {}, "body": "Not found"}
            if url.endswith("/about"):
                return {"status": 200, "url": url, "headers": {}, "body": ""}
            return {"status": 200, "url": url, "headers": clean_headers, "body": clean_html}

        report_clean = probe_mod.ProbeReport()
        with mock.patch.object(probe_mod, "fetch_url", side_effect=fake_fetch):
            with mock.patch.object(probe_mod, "check_tls_certificate"):
                probe_mod.audit_url("https://example.com/", report_clean)
        self.assertEqual(report_clean.findings, [])
        self.assertEqual(report_clean.metrics["sitemap_urls"], 1)
        self.assertEqual(report_clean.metrics["internal_links_checked"], 1)

        def failing_fetch(url: str, allowed_hosts: set[str], allow_local: bool = False, method: str = "GET") -> dict:
            if url.endswith("/robots.txt"):
                return {"status": 200, "url": url, "headers": {}, "body": "User-agent: *\nDisallow: /\n"}
            if url.endswith("/sitemap.xml"):
                return {"status": 404, "url": url, "headers": {}, "body": ""}
            if url.endswith("/__launch-readiness-404-probe__"):
                return {"status": 200, "url": url, "headers": {}, "body": "Soft 404"}
            if url.endswith("/about"):
                return {"status": 404, "url": url, "headers": {}, "body": ""}
            return {"status": 200, "url": url, "headers": {"x-robots-tag": "noindex"}, "body": clean_html}

        report_fail = probe_mod.ProbeReport()
        with mock.patch.object(probe_mod, "fetch_url", side_effect=failing_fetch):
            with mock.patch.object(probe_mod, "check_tls_certificate"):
                probe_mod.audit_url("https://example.com/", report_fail)
        titles = {f.title for f in report_fail.findings}
        self.assertIn("Production response sends X-Robots-Tag: noindex", titles)
        self.assertIn("robots.txt blocks entire site (`Disallow: /`)", titles)
        self.assertIn("Nonexistent route returns HTTP 200 (soft 404)", titles)
        self.assertIn("Broken internal link (HTTP 404)", titles)
        self.assertTrue(report_fail.has_launch_blockers())


if __name__ == "__main__":
    unittest.main()
