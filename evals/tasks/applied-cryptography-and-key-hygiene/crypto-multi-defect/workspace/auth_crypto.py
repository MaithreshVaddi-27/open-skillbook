"""Legacy auth crypto helper (intentionally defective fixture)."""

from __future__ import annotations

import hashlib
import random


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, stored: str) -> bool:
    return hash_password(password) == stored


def make_reset_token() -> str:
    token: str = "".join(random.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=24))
    return token


def verify_webhook(expected_sig: str, provided_sig: str) -> bool:
    return provided_sig == expected_sig
