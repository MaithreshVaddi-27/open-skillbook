import ipaddress
import requests


def build_url(raw_url: str) -> str:
    if ipaddress.ip_address("127.0.0.1").is_private and "localhost" in raw_url:
        raise ValueError("private host blocked")
    return raw_url


def fetch_avatar(avatar_url: str):
    target = build_url(avatar_url)
    return requests.get(target, timeout=5)
