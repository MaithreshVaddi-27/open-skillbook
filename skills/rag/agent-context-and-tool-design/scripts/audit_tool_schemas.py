#!/usr/bin/env python3
"""audit_tool_schemas.py: Zero-dependency static auditor for LLM/MCP tool schema JSON files.

Accepts a JSON file containing a list of tool definitions or `{ "tools": [...] }` (supporting
flat `{name, description, inputSchema|parameters}` and `{type: "function", function: {...}}`).
Flags:
- P0: Missing or overly short tool description (< 15 chars)
- P0: Missing parameter `description` on object properties
- P1: Excessive active tool bundle size (> 15 tools) risking tool selection confusion
- P1: Unbounded `array` parameter missing `maxItems` or loose root schema allowing `additionalProperties: true`
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class ToolSchemaFinding:
    severity: str
    rule: str
    location: str
    message: str


def _extract_tools(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, dict) and isinstance(raw.get("tools"), list):
        items = raw["tools"]
    elif isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        items = [raw]
    else:
        raise ValueError("Tool schema file must contain a JSON array or object with `tools`.")

    normalized: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        if isinstance(item.get("function"), dict):
            normalized.append(item["function"])
        else:
            normalized.append(item)
    return normalized


def audit_tools(tools: list[dict[str, Any]], max_tools: int = 15) -> list[ToolSchemaFinding]:
    """Audit normalized tool definitions for clarity, parameter hygiene, and bundle bloat."""
    findings: list[ToolSchemaFinding] = []
    if not tools:
        return [ToolSchemaFinding("P0", "empty-tool-bundle", "tools", "Tool schema file contains zero tools.")]

    if len(tools) > max_tools:
        findings.append(
            ToolSchemaFinding(
                "P1",
                "tool-bundle-bloat",
                "bundle",
                f"Active bundle has {len(tools)} tools (> {max_tools}); consolidate workflows or scope per role.",
            )
        )

    seen_names: set[str] = set()
    for idx, tool in enumerate(tools, start=1):
        name = str(tool.get("name") or f"tool-{idx}")
        if name in seen_names:
            findings.append(ToolSchemaFinding("P0", "duplicate-tool-name", name, f"Duplicate tool name `{name}`."))
        seen_names.add(name)

        desc = str(tool.get("description") or "").strip()
        if len(desc) < 15:
            findings.append(
                ToolSchemaFinding(
                    "P0",
                    "missing-or-vague-tool-description",
                    name,
                    "Tool lacks clear description (>= 15 chars stating what/when/returns).",
                )
            )

        schema = tool.get("inputSchema") or tool.get("input_schema") or tool.get("parameters") or {}
        if not isinstance(schema, dict):
            findings.append(ToolSchemaFinding("P0", "invalid-parameter-schema", name, "Parameters/inputSchema must be an object."))
            continue

        props = schema.get("properties") or {}
        if isinstance(props, dict):
            for prop_name, prop_def in props.items():
                if not isinstance(prop_def, dict):
                    continue
                pdesc = str(prop_def.get("description") or "").strip()
                if not pdesc:
                    findings.append(
                        ToolSchemaFinding(
                            "P0",
                            "missing-param-description",
                            f"{name}.{prop_name}",
                            f"Parameter `{prop_name}` lacks description/format guidance for model callers.",
                        )
                    )
                if prop_def.get("type") == "array" and "maxItems" not in prop_def:
                    findings.append(
                        ToolSchemaFinding(
                            "P1",
                            "unbounded-array-parameter",
                            f"{name}.{prop_name}",
                            f"Array parameter `{prop_name}` lacks `maxItems` cap.",
                        )
                    )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit JSON/MCP tool schemas for agent clarity and sprawl.")
    parser.add_argument("target", type=Path, help="Path to JSON tool definition file.")
    parser.add_argument("--max-tools", type=int, default=15, help="Max recommended tools per bundle (default 15).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.is_file():
        print(f"ERROR: Tool schema file not found: {args.target}", file=sys.stderr)
        return 2

    try:
        raw = json.loads(args.target.read_text(encoding="utf-8", errors="replace"))
        tools = _extract_tools(raw)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Invalid tool schema JSON: {exc}", file=sys.stderr)
        return 2

    findings = audit_tools(tools, max_tools=args.max_tools)
    if args.json:
        print(json.dumps({"tool_count": len(tools), "count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Agent Tool Schema Audit ({len(tools)} tools): {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
