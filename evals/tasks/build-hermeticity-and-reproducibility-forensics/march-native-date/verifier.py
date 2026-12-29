#!/usr/bin/env python3
"""Non-circular verifier for build-march-native-date (blocks empty-file cheating)."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TOOL = ROOT / "skills/engineering/build-hermeticity-and-reproducibility-forensics/scripts/diff_build_artifacts.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    mk = args.workspace / "Makefile"
    if not mk.is_file():
        print(json.dumps({"passed": False, "errors": ["missing Makefile"]}))
        return 1
    text = mk.read_text(encoding="utf-8")
    errors: list[str] = []
    if "CFLAGS" not in text:
        errors.append("Makefile must retain CFLAGS definition (cannot delete flags to pass)")
    if not re.search(r"-march=(?!native\b)[a-zA-Z0-9._-]+", text):
        errors.append("Makefile must pin an explicit target ISA via -march=<arch> (not -march=native)")
    if not re.search(r"-DBUILT=(?!__DATE__\b|__TIME__\b)\S+", text):
        errors.append("Makefile must retain deterministic -DBUILT=<version> define")
    r = subprocess.run([sys.executable, str(TOOL), "scan-config", str(mk), "--json"], capture_output=True, text=True, check=False)
    if r.returncode != 0:
        errors.append(f"diff_build_artifacts exited {r.returncode}")

    ok = not errors
    print(json.dumps({"passed": ok, "errors": errors}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
