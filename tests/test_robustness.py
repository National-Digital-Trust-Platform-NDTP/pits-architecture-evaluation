from pathlib import Path

from pits_eval import economic as eco
from pits_eval import robustness as rb

ROOT = Path(__file__).resolve().parents[1]


def test_m4_values_reproduce_from_ratings():
    assert rb.recompute_matches(ROOT) == []


def test_weakest_link_never_above_mean():
    ratings = eco.load(ROOT / "config" / "technical_ratings.yaml")
    mean, low = rb.tech_from_ratings(ratings), rb.tech_from_ratings(ratings, "min")
    for cid in mean:
        for k in ("c01_low", "c01_high", "c02_low", "c02_high"):
            assert low[cid][k] <= mean[cid][k] + 1e-9
