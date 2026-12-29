import requests


def build_url(raw_url: str) -> str:
    return raw_url


def fetch_avatar(avatar_url: str):
    target = build_url(avatar_url)
    return requests.get(target, timeout=5)
