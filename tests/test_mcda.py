"""Tests on synthetic data only: no PITS or candidate results are used here."""
import numpy as np
import pytest

from pits_eval.mcda import ranges_overlap, rank, score, score_bounds
from pits_eval.sensitivity import equal_weights, one_at_a_time, vary_weight
from pits_eval.value_functions import higher_is_better, lower_is_better, piecewise


def test_lower_is_better_endpoints_and_saturation():
    assert lower_is_better(5, best=10, worst=50) == 100.0     # saturates below best
    assert lower_is_better(10, best=10, worst=50) == 100.0
    assert lower_is_better(30, best=10, worst=50) == pytest.approx(50.0)
    assert lower_is_better(80, best=10, worst=50) == 0.0


def test_higher_is_better_and_piecewise():
    assert higher_is_better(99.9, worst=95, best=99.9) == 100.0
    assert higher_is_better(95, worst=95, best=99.9) == 0.0
    assert piecewise(5, [(0, 0), (10, 100)]) == pytest.approx(50.0)


def test_score_and_bounds():
    w = equal_weights(4)
    assert score(w, [100, 50, 50, 0]) == pytest.approx(50.0)
    lo, hi = score_bounds(w, [40, 40, 40, 40], [60, 60, 60, 60])
    assert (lo, hi) == (pytest.approx(40.0), pytest.approx(60.0))
    with pytest.raises(ValueError):
        score([0.5, 0.6], [10, 10])       # weights do not sum to 1


def test_rank_and_overlap():
    assert rank({"X": 70.0, "Y": 80.0, "Z": 75.0}) == ["Y", "Z", "X"]
    assert ranges_overlap((40, 60), (55, 80))
    assert not ranges_overlap((40, 50), (55, 80))


def test_vary_weight_keeps_total_one_and_proportions():
    w = np.array([0.4, 0.3, 0.2, 0.1])
    out = vary_weight(w, 0, 0.7)
    assert out.sum() == pytest.approx(1.0)
    assert out[0] == pytest.approx(0.7)
    assert out[1] / out[2] == pytest.approx(0.3 / 0.2)


def test_one_at_a_time_finds_a_reversal_in_a_constructed_case():
    w = np.array([0.5, 0.5])
    cands = {"P": [90.0, 10.0], "Q": [10.0, 90.0]}       # synthetic: opposite strengths
    _, reversals = one_at_a_time(w, cands, steps=[0.2, 0.4, 0.6, 0.8])
    assert reversals                                      # leader changes as weight shifts
