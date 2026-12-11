#!/usr/bin/env python3
"""Tests for scripts/harness_smoke.py invocation detection (offline)."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "harness_smoke.py"
SPEC = importlib.util.spec_from_file_location("harness_smoke", SCRIPT)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules["harness_smoke"] = mod
SPEC.loader.exec_module(mod)


class InvokedDetectionTests(unittest.TestCase):
    def test_structured_hosts_require_tool_event(self) -> None:
        event = '{"type":"tool_use","tool":"skill","name":"root-cause-debugger"}'
        bare = "skills available: root-cause-debugger, ui-ux-laws"
        for host in ("opencode", "claude"):
            self.assertTrue(mod.invoked_in_output(host, event), host)
            self.assertFalse(mod.invoked_in_output(host, bare), host)

    def test_text_hosts_require_installed_path_not_bare_name(self) -> None:
        # Regression: the match prompt asks hosts to list skills first, so a
        # bare name substring proved discovery listing, not invocation.
        agy_path = "loaded .agents/skills/root-cause-debugger/SKILL.md"
        droid_path = "loaded .factory/skills/root-cause-debugger/SKILL.md"
        listing = "root-cause-debugger\nui-ux-laws\n"
        self.assertTrue(mod.invoked_in_output("agy", agy_path))
        self.assertTrue(mod.invoked_in_output("droid", droid_path))
        self.assertFalse(mod.invoked_in_output("agy", listing))
        self.assertFalse(mod.invoked_in_output("droid", listing))


    def test_auth_error_markers_cover_billing_block(self) -> None:
        # Regression: Droid 402 "No active subscription" matched no auth marker,
        # so a billing-blocked host would exit 1 (FAIL) instead of 2 (BLOCKED).
        self.assertTrue(mod.is_auth_error("Not logged in · Please run /login"))
        self.assertTrue(mod.is_auth_error(
            '402 {"detail":"No active subscription found.","status":402,"title":"Payment Required"}'))
        self.assertFalse(mod.invoked_in_output("droid", "Payment Required"))


if __name__ == "__main__":
    unittest.main()
