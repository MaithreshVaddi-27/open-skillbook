#!/usr/bin/env python3
"""Deterministic numerical verifier for logsumexp-drift task."""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import random
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    target = args.workspace / "stats_kernel.py"
    errors: list[str] = []
    if not target.is_file():
        print(json.dumps({"passed": False, "errors": ["missing stats_kernel.py"]}))
        return 1

    spec = importlib.util.spec_from_file_location("stats_kernel_under_test", target)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    try:
        lse = mod.logsumexp([1000.0, 1001.0])
        expected_lse = 1001.0 + math.log1p(math.exp(-1.0))
        if not math.isclose(lse, expected_lse, rel_tol=1e-12, abs_tol=1e-12):
            errors.append(f"logsumexp([1000, 1001])={lse} != {expected_lse}")
    except OverflowError:
        errors.append("logsumexp overflowed on [1000.0, 1001.0]")

    sg = mod.small_growth(1e-12)
    if not math.isclose(sg, 1e-12, rel_tol=1e-9, abs_tol=0.0):
        errors.append(f"small_growth(1e-12) lost precision: {sg!r}")

    drift_vals = [1e16] + [1.0] * 100 + [-1e16]
    s = mod.accurate_sum(drift_vals)
    if not math.isclose(s, 100.0, rel_tol=0.0, abs_tol=1e-9):
        errors.append(f"accurate_sum suffered catastrophic cancellation: {s!r} != 100.0")

    if not mod.close_enough(0.1 + 0.2, 0.3):
        errors.append("close_enough(0.1 + 0.2, 0.3) returned False")

    before_state = random.getstate()
    s1 = mod.sample_offsets(5, seed=99)
    after_state = random.getstate()
    s2 = mod.sample_offsets(5, seed=99)
    if s1 != s2:
        errors.append("sample_offsets is not deterministic for a given seed")
    if after_state != before_state:
        errors.append("sample_offsets mutated global random module state")

    passed = not errors
    print(json.dumps({"passed": passed, "errors": errors}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
