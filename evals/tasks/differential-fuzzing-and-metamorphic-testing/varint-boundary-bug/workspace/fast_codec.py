import json
import sys


def encode_len_buggy(length: int) -> list[int]:
    # Bug: drops continuation bit at 128+ boundary.
    return [length & 0x7F]


def main() -> None:
    req = json.loads(sys.stdin.readline())
    buf = req["input"]
    out = encode_len_buggy(len(buf)) + list(buf)
    print(json.dumps({"ok": True, "value": out}))


if __name__ == "__main__":
    main()
