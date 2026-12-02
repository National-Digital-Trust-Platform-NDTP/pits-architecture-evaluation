"""Tests on synthetic data only: no PITS or candidate results are used here."""
import numpy as np
import pytest

from pits_eval.ahp import aggregate_group, build_matrix, consistency, priority_vector


def consistent_matrix(w):
    w = np.asarray(w, dtype=float)
    return np.outer(w, 1.0 / w)


def test_consistent_matrix_recovers_weights_and_zero_cr():
    w = np.array([0.4, 0.3, 0.15, 0.1, 0.03, 0.02])
    a = consistent_matrix(w)
    got, lam = priority_vector(a)
    assert np.allclose(got, w / w.sum())
    assert lam == pytest.approx(6.0)
    assert consistency(a)["cr"] == pytest.approx(0.0, abs=1e-9)


def test_random_index_for_six_criteria():
    assert consistency(consistent_matrix([1, 1, 1, 1, 1, 1]))["ri"] == 1.24


def test_build_matrix_is_reciprocal_and_complete():
    n = 4
    j = {(i, k): float(1 + i + k) for i in range(n) for k in range(i + 1, n)}
    a = build_matrix(n, j)
    assert np.allclose(a * a.T, 1.0)
    with pytest.raises(ValueError):
        build_matrix(n, {(0, 1): 2.0})


def test_inconsistent_matrix_has_positive_cr():
    j = {(0, 1): 9, (0, 2): 1, (1, 2): 9}   # deliberately contradictory judgements
    cr = consistency(build_matrix(3, j))["cr"]
    assert cr > 0.10


def test_group_geometric_mean_of_identical_matrices_is_unchanged():
    a = consistent_matrix([0.5, 0.3, 0.2])
    assert np.allclose(aggregate_group([a, a, a]), a)
