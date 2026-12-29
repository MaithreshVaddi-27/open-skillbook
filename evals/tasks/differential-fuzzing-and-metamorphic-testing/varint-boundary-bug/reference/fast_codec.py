import json
import sys


def encode_len_fixed(length: int) -> list[int]:
    out = []
    n = length
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return out


def main() -> None:
    req = json.loads(sys.stdin.readline())
    buf = req["input"]
    out = encode_len_fixed(len(buf)) + list(buf)
    print(json.dumps({"ok": True, "value": out}))


if __name__ == "__main__":
    main()
