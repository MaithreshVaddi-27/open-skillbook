#!/usr/bin/env python3
"""diff_wire_contracts.py: Zero-dependency OpenAPI JSON & JSON Schema breaking-change auditor.

Compares `<old.json>` vs `<new.json>` (supporting raw JSON Schema objects, `definitions` /
`$defs`, and OpenAPI 3.x `paths` + `components.schemas`) and detects breaking shifts:
- P0: Removed object properties, newly added `required` fields (on request/root schemas),
      changed scalar `type`, narrowed `enum` values, removed OpenAPI operations, or removed
      existing success `2xx` HTTP responses
- P1: Newly added `enum` values on response schemas (breaks strict closed switches)
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class ContractDiffFinding:
    severity: str
    rule: str
    location: str
    message: str


def _resolve_ref(node: Any, root: dict[str, Any], seen: frozenset[str] = frozenset()) -> dict[str, Any]:
    """Resolve local JSON Pointer `$ref` (`#/...`) safely with cycle detection."""
    if not isinstance(node, dict):
        return {}
    ref = node.get("$ref")
    if not isinstance(ref, str) or not ref.startswith("#/") or ref in seen:
        return node
    cur: Any = root
    for raw_part in ref[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return node
    if not isinstance(cur, dict):
        return node
    resolved = _resolve_ref(cur, root, seen | {ref})
    # Preserve sibling annotations (JSON Schema 2020-12 / OpenAPI 3.1)
    if len(node) > 1:
        merged = dict(resolved)
        for k, v in node.items():
            if k != "$ref":
                merged[k] = v
        return merged
    return resolved


def _diff_schema(
    old: dict[str, Any],
    new: dict[str, Any],
    loc: str,
    role: str = "contract",
    old_root: dict[str, Any] | None = None,
    new_root: dict[str, Any] | None = None,
    visited_refs: frozenset[tuple[str, str]] = frozenset(),
) -> list[ContractDiffFinding]:
    findings: list[ContractDiffFinding] = []
    o_root = old_root if old_root is not None else old
    n_root = new_root if new_root is not None else new

    ref_pair = (str(old.get("$ref") or ""), str(new.get("$ref") or ""))
    if ref_pair != ("", "") and ref_pair in visited_refs:
        return findings
    next_visited = visited_refs | ({ref_pair} if ref_pair != ("", "") else set())

    old = _resolve_ref(old, o_root)
    new = _resolve_ref(new, n_root)

    old_type = old.get("type")
    new_type = new.get("type")
    if old_type is not None and new_type is not None and old_type != new_type:
        findings.append(
            ContractDiffFinding(
                "P0",
                "schema-type-changed",
                loc,
                f"Type changed from `{old_type}` to `{new_type}`.",
            )
        )

    old_enum = old.get("enum")
    new_enum = new.get("enum")
    if isinstance(old_enum, list) and isinstance(new_enum, list):
        removed = [v for v in old_enum if v not in new_enum]
        added = [v for v in new_enum if v not in old_enum]
        if removed:
            findings.append(
                ContractDiffFinding(
                    "P0",
                    "enum-values-removed",
                    loc,
                    f"Enum removed previously valid value(s): {removed}.",
                )
            )
        if added and role == "response":
            findings.append(
                ContractDiffFinding(
                    "P1",
                    "response-enum-expanded",
                    loc,
                    f"Response enum added {added}; ensure older clients handle unknown variants safely.",
                )
            )

    old_props = old.get("properties") if isinstance(old.get("properties"), dict) else {}
    new_props = new.get("properties") if isinstance(new.get("properties"), dict) else {}
    old_req = set(old.get("required") or [])
    new_req = set(new.get("required") or [])

    for req_field in sorted(new_req - old_req):
        if role in {"request", "contract"}:
            findings.append(
                ContractDiffFinding(
                    "P0",
                    "newly-required-field",
                    f"{loc}.{req_field}",
                    f"Field `{req_field}` became required; older senders omitting it will fail validation.",
                )
            )

    for prop_name, old_sub in sorted(old_props.items()):
        if prop_name not in new_props:
            findings.append(
                ContractDiffFinding(
                    "P0",
                    "property-removed",
                    f"{loc}.{prop_name}",
                    f"Property `{prop_name}` was removed or renamed; breaks existing {role} consumers.",
                )
            )
        elif isinstance(old_sub, dict) and isinstance(new_props.get(prop_name), dict):
            findings.extend(
                _diff_schema(old_sub, new_props[prop_name], f"{loc}.{prop_name}", role=role,
                             old_root=o_root, new_root=n_root, visited_refs=next_visited)
            )

    # Array items recursion
    if isinstance(old.get("items"), dict) and isinstance(new.get("items"), dict):
        findings.extend(
            _diff_schema(old["items"], new["items"], f"{loc}[]", role=role,
                         old_root=o_root, new_root=n_root, visited_refs=next_visited)
        )

    # Composition keywords (allOf / oneOf / anyOf)
    for comp in ("allOf", "oneOf", "anyOf"):
        old_list = old.get(comp) if isinstance(old.get(comp), list) else []
        new_list = new.get(comp) if isinstance(new.get(comp), list) else []
        if old_list and new_list:
            for idx, (o_item, n_item) in enumerate(zip(old_list, new_list)):
                if isinstance(o_item, dict) and isinstance(n_item, dict):
                    findings.extend(
                        _diff_schema(o_item, n_item, f"{loc}.{comp}[{idx}]", role=role,
                                     old_root=o_root, new_root=n_root, visited_refs=next_visited)
                    )
            if len(new_list) < len(old_list):
                findings.append(
                    ContractDiffFinding("P0", "composition-branch-removed", f"{loc}.{comp}",
                                        f"`{comp}` shrunk from {len(old_list)} to {len(new_list)} branch(es).")
                )

    return findings


def _diff_parameters(
    old_params: list[Any],
    new_params: list[Any],
    loc: str,
    old_root: dict[str, Any],
    new_root: dict[str, Any],
) -> list[ContractDiffFinding]:
    findings: list[ContractDiffFinding] = []
    old_idx = {
        (p.get("in"), p.get("name")): p
        for raw in old_params
        for p in [_resolve_ref(raw, old_root)]
        if p.get("name") and p.get("in")
    }
    new_idx = {
        (p.get("in"), p.get("name")): p
        for raw in new_params
        for p in [_resolve_ref(raw, new_root)]
        if p.get("name") and p.get("in")
    }
    for key, op in sorted(old_idx.items()):
        p_in, p_name = key
        if key not in new_idx:
            findings.append(ContractDiffFinding("P0", "parameter-removed", f"{loc} param({p_in}:{p_name})",
                                                f"Parameter `{p_name}` ({p_in}) removed."))
            continue
        np = new_idx[key]
        if not op.get("required") and np.get("required"):
            findings.append(ContractDiffFinding("P0", "parameter-became-required", f"{loc} param({p_in}:{p_name})",
                                                f"Parameter `{p_name}` ({p_in}) became required."))
        if isinstance(op.get("schema"), dict) and isinstance(np.get("schema"), dict):
            findings.extend(_diff_schema(op["schema"], np["schema"], f"{loc} param({p_in}:{p_name})",
                                         role="request", old_root=old_root, new_root=new_root))
    for key, np in sorted(new_idx.items()):
        if key not in old_idx and np.get("required"):
            p_in, p_name = key
            findings.append(ContractDiffFinding("P0", "newly-required-parameter", f"{loc} param({p_in}:{p_name})",
                                                f"New required parameter `{p_name}` ({p_in}) breaks older callers."))
    return findings


def diff_contracts(old: dict[str, Any], new: dict[str, Any]) -> list[ContractDiffFinding]:
    """Compare two JSON Schema or OpenAPI 3 JSON documents for breaking wire changes."""
    findings: list[ContractDiffFinding] = []

    if "paths" in old or "paths" in new:
        old_paths = old.get("paths") or {}
        new_paths = new.get("paths") or {}
        for path_key, old_ops in sorted(old_paths.items()):
            if path_key not in new_paths:
                findings.append(ContractDiffFinding("P0", "endpoint-removed", path_key, f"Endpoint `{path_key}` removed."))
                continue
            new_ops = new_paths[path_key]
            for method, old_op in sorted((old_ops or {}).items()):
                if method.startswith("x-") or not isinstance(old_op, dict):
                    continue
                if method not in (new_ops or {}):
                    findings.append(
                        ContractDiffFinding("P0", "operation-removed", f"{method.upper()} {path_key}", "HTTP operation removed.")
                    )
                    continue
                new_op = new_ops[method]
                old_params = list(old_ops.get("parameters") or []) + list(old_op.get("parameters") or [])
                new_params = list((new_ops or {}).get("parameters") or []) + list(new_op.get("parameters") or [])
                if old_params or new_params:
                    findings.extend(_diff_parameters(old_params, new_params, f"{method.upper()} {path_key}", old, new))
                old_req_json = (((old_op.get("requestBody") or {}).get("content") or {}).get("application/json") or {}).get("schema")
                new_req_json = (((new_op.get("requestBody") or {}).get("content") or {}).get("application/json") or {}).get("schema")
                if isinstance(old_req_json, dict) and isinstance(new_req_json, dict):
                    findings.extend(_diff_schema(old_req_json, new_req_json, f"{method.upper()} {path_key} request",
                                                 role="request", old_root=old, new_root=new))
                old_resps = old_op.get("responses") or {}
                new_resps = new_op.get("responses") or {}
                for status, old_r in sorted(old_resps.items()):
                    if status.startswith("2") and status not in new_resps:
                        findings.append(
                            ContractDiffFinding("P0", "success-status-removed", f"{method.upper()} {path_key} {status}", f"Success status {status} removed.")
                        )
                        continue
                    old_rs = (((old_r or {}).get("content") or {}).get("application/json") or {}).get("schema")
                    new_rs = (((new_resps.get(status) or {}).get("content") or {}).get("application/json") or {}).get("schema")
                    if isinstance(old_rs, dict) and isinstance(new_rs, dict):
                        findings.extend(_diff_schema(old_rs, new_rs, f"{method.upper()} {path_key} {status}",
                                                     role="response", old_root=old, new_root=new))

        old_schemas = ((old.get("components") or {}).get("schemas")) or {}
        new_schemas = ((new.get("components") or {}).get("schemas")) or {}
        for name, oschema in sorted(old_schemas.items()):
            if name not in new_schemas:
                findings.append(ContractDiffFinding("P0", "component-schema-removed", f"components.schemas.{name}", f"Schema `{name}` removed."))
            elif isinstance(oschema, dict) and isinstance(new_schemas.get(name), dict):
                findings.extend(_diff_schema(oschema, new_schemas[name], f"components.schemas.{name}",
                                             role="contract", old_root=old, new_root=new))
        return findings

    findings.extend(_diff_schema(old, new, "root", role="contract", old_root=old, new_root=new))
    for defs_key in ("$defs", "definitions"):
        old_defs = old.get(defs_key) or {}
        new_defs = new.get(defs_key) or {}
        for name, odef in sorted(old_defs.items()):
            if name not in new_defs:
                findings.append(ContractDiffFinding("P0", "definition-removed", f"{defs_key}.{name}", f"Definition `{name}` removed."))
            elif isinstance(odef, dict) and isinstance(new_defs.get(name), dict):
                findings.extend(_diff_schema(odef, new_defs[name], f"{defs_key}.{name}",
                                             role="contract", old_root=old, new_root=new))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Detect breaking wire/schema changes between two JSON contracts.")
    parser.add_argument("old_contract", type=Path, help="Baseline OpenAPI JSON or JSON Schema file.")
    parser.add_argument("new_contract", type=Path, help="Candidate OpenAPI JSON or JSON Schema file.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.old_contract.is_file() or not args.new_contract.is_file():
        print("ERROR: Both baseline and candidate JSON contract files must exist.", file=sys.stderr)
        return 2

    try:
        old_data = json.loads(args.old_contract.read_text(encoding="utf-8", errors="replace"))
        new_data = json.loads(args.new_contract.read_text(encoding="utf-8", errors="replace"))
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Failed parsing JSON contracts: {exc}", file=sys.stderr)
        return 2

    findings = diff_contracts(old_data, new_data)
    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Wire Contract Diff Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
