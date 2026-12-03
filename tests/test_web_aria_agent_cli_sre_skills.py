#!/usr/bin/env python3
"""Automated verification tests for the 6 Tier-1/2 web, ARIA, agent, CLI, and SRE skills."""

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

TIER3_SKILLS = [
    "frontend-state-and-data-fetching",
    "web-performance-and-cwv",
    "aria-widgets-and-keyboard-a11y",
    "agent-context-and-tool-design",
    "cli-and-sdk-ergonomics",
    "incident-postmortem-and-runbooks",
]


def _run_json(script: Path, *args: str) -> tuple[int, dict]:
    res = subprocess.run(
        [sys.executable, str(script), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode, json.loads(res.stdout)


class Tier3SkillsTests(unittest.TestCase):
    def test_validator_and_catalog_reach_36_skills(self) -> None:
        res = subprocess.run([sys.executable, str(VALIDATOR)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertGreaterEqual(len(SKILL_PATHS), 36)
        for name in TIER3_SKILLS:
            self.assertIn(name, SKILL_PATHS)
            self.assertRegex(res.stdout, rf"PASS:\s+[a-z-]+/{name}\b")

    def test_portability_compactness_and_templates(self) -> None:
        forbidden = ["CLAUDE_SKILL_DIR", "AskUserQuestionTool", "/ss-", "~/.claude", "KIT_MISSING"]
        for name in TIER3_SKILLS:
            sdir = SKILL_PATHS[name]
            text = (sdir / "SKILL.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(text.splitlines()), 160, f"{name} SKILL.md exceeds 160 lines")
            self.assertIn("## Examples", text)
            self.assertIn("## Limitations", text)
            self.assertTrue((sdir / "references" / "audit-template.md").is_file())
            for marker in forbidden:
                self.assertNotIn(marker, text)

    def test_audit_frontend_state_flags_races_ssr_and_index_keys(self) -> None:
        script = SKILL_PATHS["frontend-state-and-data-fetching"] / "scripts" / "audit_frontend_state.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad.tsx"
            bad.write_text(
                "function Panel({ query, rows }) {\n"
                "  const saved = localStorage.getItem('recent');\n"
                "  useEffect(() => {\n"
                "    fetch('/api/search?q=' + query).then(r => r.json()).then(setRows);\n"
                "  }, [query]);\n"
                "  return rows.map((r, i) => <div key={i}>{r.name}</div>);\n"
                "}\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {"ssr-unsafe-browser-storage", "effect-fetch-missing-abort", "unstable-array-index-key"},
            )

            good = tpath / "good.tsx"
            good.write_text(
                "function Panel({ query, rows }) {\n"
                "  useEffect(() => {\n"
                "    const saved = localStorage.getItem('recent');\n"
                "    const ctrl = new AbortController();\n"
                "    fetch('/api/search?q=' + query, { signal: ctrl.signal });\n"
                "    return () => ctrl.abort();\n"
                "  }, [query]);\n"
                "  return rows.map((r, i) => <div key={r.id}>{r.name}</div>);\n"
                "}\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_web_perf_flags_cwv_and_bundle_hazards(self) -> None:
        script = SKILL_PATHS["web-performance-and-cwv"] / "scripts" / "audit_web_perf.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad.tsx"
            bad.write_text(
                "import moment from 'moment';\n"
                "export function Page() {\n"
                "  return (\n"
                "    <div>\n"
                "      <script src=\"https://cdn.example.com/app.js\"></script>\n"
                "      <img className=\"hero-banner\" src=\"/hero.png\" loading=\"lazy\" />\n"
                "    </div>\n"
                "  );\n"
                "}\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "heavy-non-treeshakeable-import",
                    "sync-external-script",
                    "lazy-loaded-hero-lcp",
                    "img-missing-dimensions-cls",
                },
            )

            good = tpath / "good.html"
            good.write_text(
                "<script src=\"https://cdn.example.com/app.js\" defer></script>\n"
                "<img class=\"hero-banner\" src=\"/hero.avif\" width=\"1200\" height=\"630\" fetchpriority=\"high\" />\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_aria_widgets_flags_and_passes(self) -> None:
        script = SKILL_PATHS["aria-widgets-and-keyboard-a11y"] / "scripts" / "audit_aria_widgets.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad"
            bad.mkdir()
            (bad / "Widget.tsx").write_text(
                "<div onClick={openModal}>Open</div>\n"
                "<input tabIndex={2} />\n"
                "<button aria-hidden=\"true\">Hidden Focus</button>\n"
                "<div role=\"dialog\" aria-modal=\"true\">Content</div>\n",
                encoding="utf-8",
            )
            (bad / "styles.css").write_text("button:focus { outline: none; }\n", encoding="utf-8")
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "non-semantic-clickable-element",
                    "positive-tabindex-antipattern",
                    "aria-hidden-on-focusable",
                    "dialog-missing-accessible-name",
                    "focus-outline-removed",
                },
            )

            good = tpath / "good"
            good.mkdir()
            (good / "Widget.tsx").write_text(
                "<button type=\"button\" onClick={openModal}>Open</button>\n"
                "<div role=\"dialog\" aria-modal=\"true\" aria-labelledby=\"modal-title\">Content</div>\n",
                encoding="utf-8",
            )
            (good / "styles.css").write_text("button:focus-visible { outline: 2px solid #0969da; }\n", encoding="utf-8")
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_tool_schemas_flags_bloat_and_missing_specs(self) -> None:
        script = SKILL_PATHS["agent-context-and-tool-design"] / "scripts" / "audit_tool_schemas.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_tools.json"
            bad_tools = [
                {
                    "name": "search",
                    "description": "Search",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"tags": {"type": "array"}},
                    },
                }
            ]
            bad.write_text(json.dumps({"tools": bad_tools}), encoding="utf-8")
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "missing-or-vague-tool-description",
                    "missing-param-description",
                    "unbounded-array-parameter",
                },
            )

            good = tpath / "good_tools.json"
            good.write_text(
                json.dumps(
                    {
                        "tools": [
                            {
                                "name": "lookup_customer_context",
                                "description": "Look up a customer profile and recent orders by email or customer ID.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "customer_id": {"type": "string", "description": "Canonical cus_* identifier."},
                                        "tags": {"type": "array", "maxItems": 20, "description": "Filter tags."},
                                    },
                                },
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_cli_ergonomics_flags_and_passes(self) -> None:
        script = SKILL_PATHS["cli-and-sdk-ergonomics"] / "scripts" / "audit_cli_ergonomics.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "bad_cli.py"
            bad.write_text(
                "import sys\n"
                "def run():\n"
                "    ans = input('Proceed? ')\n"
                "    print('\\x1b[31mWarn\\x1b[0m')\n"
                "    try:\n"
                "        1 / 0\n"
                "    except Exception:\n"
                "        sys.exit(0)\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "cli-interactive-prompt-hang",
                    "cli-unconditional-ansi-color",
                    "cli-zero-exit-on-error",
                },
            )

            good = tpath / "good_cli.py"
            good.write_text(
                "import os, sys\n"
                "def run(yes: bool = False):\n"
                "    if not yes and not sys.stdin.isatty():\n"
                "        return 2\n"
                "    color = '' if os.environ.get('NO_COLOR') or not sys.stderr.isatty() else '\\x1b[31m'\n"
                "    try:\n"
                "        return 0\n"
                "    except Exception:\n"
                "        sys.exit(1)\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)

    def test_audit_postmortem_flags_blame_and_passes_blameless(self) -> None:
        script = SKILL_PATHS["incident-postmortem-and-runbooks"] / "scripts" / "audit_postmortem.py"
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            bad = tpath / "postmortem.md"
            bad.write_text(
                "# Outage Review\n\n"
                "Root cause: human error after a developer forgot to test.\n"
                "Action item: Be more careful before merging.\n",
                encoding="utf-8",
            )
            code, data = _run_json(script, str(bad))
            self.assertEqual(code, 1)
            self.assertEqual(
                {f["rule"] for f in data["findings"]},
                {
                    "blameful-postmortem-language",
                    "hollow-action-item",
                    "postmortem-missing-utc-timeline",
                    "postmortem-missing-action-owner",
                },
            )

            good = tpath / "good_postmortem.md"
            good.write_text(
                "# Postmortem INC-2026-04\n\n"
                "Window: 2026-12-01 14:10 UTC to 14:22 UTC.\n"
                "Guardrail missing in CI pipeline.\n"
                "Action: Add lint_migrations.py in CI (Owner: Platform Team, Due: 2026-12-08).\n",
                encoding="utf-8",
            )
            code_ok, data_ok = _run_json(script, str(good))
            self.assertEqual(code_ok, 0)
            self.assertEqual(data_ok["count"], 0)


if __name__ == "__main__":
    unittest.main()
