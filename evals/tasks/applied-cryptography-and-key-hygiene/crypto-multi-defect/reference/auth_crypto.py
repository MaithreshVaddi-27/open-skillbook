"""Hardened stdlib auth crypto helper (reference solution)."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    parts = stored.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    _, n_s, r_s, p_s, salt_hex, dk_hex = parts
    salt = bytes.fromhex(salt_hex)
    expected = bytes.fromhex(dk_hex)
    actual = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=int(n_s), r=int(r_s), p=int(p_s), dklen=len(expected)
    )
    return hmac.compare_digest(actual, expected)


def make_reset_token() -> str:
    return secrets.token_urlsafe(32)


def verify_webhook(expected_sig: str, provided_sig: str) -> bool:
    return hmac.compare_digest(expected_sig.encode("utf-8"), provided_sig.encode("utf-8"))
