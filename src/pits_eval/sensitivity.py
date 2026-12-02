"""Deterministic sensitivity analysis: weight variation and rank reversals."""
from __future__ import annotations

import numpy as np

from .mcda import rank, score


def equal_weights(n: int) -> np.ndarray:
    return np.full(n, 1.0 / n)


def vary_weight(weights, i: int, new_weight: float) -> np.ndarray:
    """Set weight i to `new_weight`; rescale the others proportionally so the total stays 1."""
    w = np.asarray(weights, dtype=float)
    if not 0 < new_weight < 1:
        raise ValueError("new_weight must be in (0, 1)")
    others = np.delete(np.arange(len(w)), i)
    out = np.empty_like(w)
    out[i] = new_weight
    out[others] = w[others] / w[others].sum() * (1.0 - new_weight)
    return out


def one_at_a_time(weights, candidate_values: dict[str, list[float]], steps=None):
    """For each criterion, vary its weight over `steps` and record the ranking.

    Returns {criterion_index: [(weight, ranking), ...]} and the list of reversal points
    (criterion_index, weight_before, weight_after) where the leading candidate changes.
    """
    steps = np.linspace(0.05, 0.60, 12) if steps is None else steps
    table, reversals = {}, []
    for i in range(len(weights)):
        rows, previous_leader, previous_w = [], None, None
        for new_w in steps:
            w = vary_weight(weights, i, float(new_w))
            ranking = rank({c: score(w, v) for c, v in candidate_values.items()})
            rows.append((float(new_w), ranking))
            if previous_leader is not None and ranking[0] != previous_leader:
                reversals.append((i, previous_w, float(new_w)))
            previous_leader, previous_w = ranking[0], float(new_w)
        table[i] = rows
    return table, reversals
