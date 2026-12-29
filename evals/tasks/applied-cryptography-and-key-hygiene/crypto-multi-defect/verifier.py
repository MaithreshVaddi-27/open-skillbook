#!/usr/bin/env python3
"""Deterministic behavioral + static verifier for crypto-multi-defect task."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    target = args.workspace / "auth_crypto.py"
    errors: list[str] = []
    if not target.is_file():
        print(json.dumps({"passed": False, "errors": ["missing auth_crypto.py"]}))
        return 1

    src = target.read_text(encoding="utf-8")
    if "random." in src or "import random" in src:
        errors.append("must not use predictable stdlib `random`")
    if "compare_digest" not in src:
        errors.append("must use hmac.compare_digest for constant-time comparison")
    if "scrypt" not in src and "pbkdf2_hmac" not in src and "argon2" not in src.lower():
        errors.append("must use a salted memory-hard/iterated KDF (scrypt/argon2/pbkdf2_hmac)")

    spec = importlib.util.spec_from_file_location("auth_crypto_under_test", target)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    h1 = mod.hash_password("correct-horse-battery-staple")
    h2 = mod.hash_password("correct-horse-battery-staple")
    if h1 == h2:
        errors.append("password hash lacks per-password random salt")
    if not mod.verify_password("correct-horse-battery-staple", h1):
        errors.append("verify_password rejected valid password")
    if mod.verify_password("wrong-password", h1):
        errors.append("verify_password accepted wrong password")

    tokens = {mod.make_reset_token() for _ in range(5)}
    if len(tokens) != 5 or any(len(t) < 22 for t in tokens):
        errors.append("reset tokens must be unique and high-entropy (>=22 chars)")

    if not mod.verify_webhook("abc123", "abc123") or mod.verify_webhook("abc123", "abc124"):
        errors.append("verify_webhook failed correctness checks")

    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
