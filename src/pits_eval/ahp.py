"""AHP criterion weights (Saaty, 1980): principal eigenvector, consistency ratio, group aggregation."""
from __future__ import annotations

import numpy as np

# Saaty random consistency index by matrix size n.
RANDOM_INDEX = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24,
                7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}


def build_matrix(n: int, judgements: dict[tuple[int, int], float]) -> np.ndarray:
    """Build a reciprocal pairwise matrix.

    `judgements[(i, j)] = v` (i < j) means criterion i is v times as valuable as criterion j
    (v > 1 favours i, v < 1 favours j). The diagonal is 1 and a_ji = 1 / a_ij.
    All n(n-1)/2 comparisons must be given.
    """
    expected = n * (n - 1) // 2
    if len(judgements) != expected:
        raise ValueError(f"expected {expected} judgements for n={n}, got {len(judgements)}")
    a = np.ones((n, n))
    for (i, j), v in judgements.items():
        if not (0 <= i < j < n):
            raise ValueError(f"judgement key must satisfy 0 <= i < j < n, got {(i, j)}")
        if v <= 0:
            raise ValueError("judgement values must be positive")
        a[i, j] = v
        a[j, i] = 1.0 / v
    return a


def priority_vector(a: np.ndarray) -> tuple[np.ndarray, float]:
    """Return (normalised weights, lambda_max) from the principal eigenvector of A."""
    eigenvalues, eigenvectors = np.linalg.eig(a)
    k = int(np.argmax(eigenvalues.real))
    w = np.abs(eigenvectors[:, k].real)
    return w / w.sum(), float(eigenvalues[k].real)


def consistency(a: np.ndarray) -> dict[str, float]:
    """CI = (lambda_max - n) / (n - 1); CR = CI / RI. CR <= 0.10 is the usual acceptance threshold."""
    n = a.shape[0]
    _, lam = priority_vector(a)
    ci = 0.0 if n <= 2 else (lam - n) / (n - 1)
    ri = RANDOM_INDEX.get(n)
    if ri is None:
        raise ValueError(f"no random index for n={n}")
    cr = 0.0 if ri == 0 else ci / ri
    return {"lambda_max": lam, "ci": ci, "ri": ri, "cr": cr}


def aggregate_group(matrices: list[np.ndarray]) -> np.ndarray:
    """Aggregate individual matrices by the element-wise geometric mean."""
    if not matrices:
        raise ValueError("no matrices to aggregate")
    stack = np.stack(matrices)
    return np.exp(np.log(stack).mean(axis=0))
