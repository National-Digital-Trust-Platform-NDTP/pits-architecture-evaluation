"""Value functions mapping an indicator value to a standardised value in [0, 100]."""
from __future__ import annotations

import numpy as np


def lower_is_better(x: float, best: float, worst: float) -> float:
    """100 at or below `best`, 0 at or above `worst`, linear between.

    Used for cost and latency. Setting `best` at the level that is good enough makes the
    function saturate: no extra value is given beyond meaningful operational need.
    """
    if not best < worst:
        raise ValueError("require best < worst for a lower-is-better function")
    return float(np.interp(x, [best, worst], [100.0, 0.0]))


def higher_is_better(x: float, worst: float, best: float) -> float:
    """0 at or below `worst`, 100 at or above `best`, linear between (for example availability)."""
    if not worst < best:
        raise ValueError("require worst < best for a higher-is-better function")
    return float(np.interp(x, [worst, best], [0.0, 100.0]))


def piecewise(x: float, points: list[tuple[float, float]]) -> float:
    """General piecewise-linear function through (x, value) points, clamped at the ends."""
    xs, vs = zip(*sorted(points))
    if min(vs) < 0 or max(vs) > 100:
        raise ValueError("values must lie in [0, 100]")
    return float(np.interp(x, xs, vs))
