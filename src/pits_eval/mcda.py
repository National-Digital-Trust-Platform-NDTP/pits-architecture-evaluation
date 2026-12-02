"""Additive multi-attribute value model (Keeney & Raiffa, 1976) with score bounds."""
from __future__ import annotations

import numpy as np


def _check_weights(w: np.ndarray) -> np.ndarray:
    w = np.asarray(w, dtype=float)
    if np.any(w <= 0):
        raise ValueError("weights must be positive")
    if not np.isclose(w.sum(), 1.0):
        raise ValueError(f"weights must sum to 1, got {w.sum()}")
    return w


def score(weights, values) -> float:
    """S_j = sum_i w_i * v_ij, with values in [0, 100]."""
    w = _check_weights(weights)
    v = np.asarray(values, dtype=float)
    if v.shape != w.shape:
        raise ValueError("weights and values must have the same length")
    if np.any(v < 0) or np.any(v > 100):
        raise ValueError("values must lie in [0, 100]")
    return float(w @ v)


def score_bounds(weights, lower, upper) -> tuple[float, float]:
    """Conservative score range for a fixed weight vector from lower and upper criterion values."""
    lo, hi = np.asarray(lower, dtype=float), np.asarray(upper, dtype=float)
    if np.any(lo > hi):
        raise ValueError("lower values must not exceed upper values")
    return score(weights, lo), score(weights, hi)


def rank(scores: dict[str, float]) -> list[str]:
    """Candidate ids in descending order of score (ties keep input order)."""
    return sorted(scores, key=lambda k: -scores[k])


def ranges_overlap(a: tuple[float, float], b: tuple[float, float]) -> bool:
    """True if two score ranges overlap, meaning evidence may not establish a definitive preference."""
    return a[0] <= b[1] and b[0] <= a[1]
