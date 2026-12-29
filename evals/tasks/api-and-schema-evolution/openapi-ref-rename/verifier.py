#!/usr/bin/env python3
"""Deterministic verifier for openapi-ref-rename task."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    v1_path = args.workspace / "openapi_v1.json"
    v2_path = args.workspace / "openapi_v2.json"
    errors: list[str] = []
    if not v1_path.is_file() or not v2_path.is_file():
        print(json.dumps({"passed": False, "errors": ["missing openapi files"]}))
        return 1

    v2 = json.loads(v2_path.read_text(encoding="utf-8"))
    schemas = (v2.get("components") or {}).get("schemas") or {}
    req = schemas.get("CreateOrderRequest") or {}
    resp = schemas.get("OrderResponse") or {}

    if "currency" in (req.get("required") or []):
        errors.append("currency must remain optional on CreateOrderRequest during rollout")
    if "currency" not in (req.get("properties") or {}):
        errors.append("currency property missing from CreateOrderRequest")
    props = resp.get("properties") or {}
    if "user_name" not in props or "username" not in props:
        errors.append("OrderResponse must dual-emit both user_name and username")
    tier_enum = ((props.get("tier") or {}).get("enum")) or []
    if "LEGACY" not in tier_enum:
        errors.append("LEGACY enum value removed from OrderResponse.tier")

    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
