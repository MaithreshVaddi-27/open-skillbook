"""Numerically stable stdlib kernel (reference solution)."""

from __future__ import annotations

import math
import random


def logsumexp(xs: list[float]) -> float:
    if not xs:
        return -math.inf
    m = max(xs)
    if math.isinf(m):
        return m
    return m + math.log(math.fsum(math.exp(x - m) for x in xs))


def small_growth(x: float) -> float:
    return math.expm1(x)


def accurate_sum(xs: list[float]) -> float:
    return math.fsum(xs)


def close_enough(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


def sample_offsets(n: int, seed: int) -> list[float]:
    rng = random.Random(seed)
    return [rng.random() for _ in range(n)]
