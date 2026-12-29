"""Numerically unstable kernel (intentionally defective fixture)."""

from __future__ import annotations

import math
import random


def logsumexp(xs: list[float]) -> float:
    return math.log(sum(math.exp(x) for x in xs))


def small_growth(x: float) -> float:
    return math.exp(x) - 1.0


def accurate_sum(xs: list[float]) -> float:
    acc = 0.0
    for x in xs:
        acc += x
    return acc


def close_enough(a: float, b: float) -> bool:
    return a == b


def sample_offsets(n: int, seed: int) -> list[float]:
    random.seed(seed)
    return [random.random() for _ in range(n)]
