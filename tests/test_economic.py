"""M5: C-03 cost model and C-05 values. Scenario volumes are inline so the tests do not depend on the M3 files."""
from pathlib import Path

import pytest

from pits_eval import economic as e

ROOT = Path(__file__).resolve().parents[1]
A = e.load(ROOT / "config" / "economic_assumptions.yaml")
G = e.load(ROOT / "config" / "governance_ratings.yaml")
SC = {
    "low": {"institutions": 3, "documents_per_institution_per_year": 200, "annual_growth": 0.0},
    "base": {"institutions": 10, "documents_per_institution_per_year": 500, "annual_growth": 0.10},
    "high": {"institutions": 30, "documents_per_institution_per_year": 1500, "annual_growth": 0.25},
}
VF = {"quantitative": {"C-03": {"best": 5000, "worst": 150000}}}


def test_year3_peak_rate_matches_e082():
    v = e.annual_volumes(SC["high"], 3)
    assert v[2] == pytest.approx(70312.5)
    assert v[2] * 0.05 / 8 == pytest.approx(439.45, abs=0.01)


def test_ethereum_fee_per_document_base_level():
    fee = e.tx_fee_eur(A, "A1", 48620, "base")
    assert fee == pytest.approx(0.278, abs=0.001)
    assert e.tx_fee_eur(A, "A4", 48620, "base") == 0.0


def test_a6_fee_is_checkpoints_times_one_transaction():
    cfg = next(c for c in A["configs"] if c["id"] == "A6/AC-02+AC-01")
    one, per_year = e.fees_by_year(A, cfg, [1000.0, 2000.0, 3000.0], "base")
    assert one == 0.0
    assert per_year[0] == pytest.approx(365 * e.tx_fee_eur(A, "A1", 23800, "base"))
    assert per_year[0] == per_year[2]  # independent of document volume


def test_ac03_batches_capped_by_documents():
    cfg = next(c for c in A["configs"] if c["id"] == "A1/AC-03")
    _, y = e.fees_by_year(A, cfg, [100.0, 1e6], "base")
    root = e.tx_fee_eur(A, "A1", 23760, "base")
    assert y[0] == pytest.approx(100 * root)      # fewer documents than days: one batch per document
    assert y[1] == pytest.approx(365 * root)      # one batch per day


def test_tco_levels_are_ordered_and_values_in_range():
    for cfg in A["configs"]:
        for s, sc in SC.items():
            t = [e.tco(A, cfg, s, sc, lv)["tco_eur"] for lv in e.LEVELS]
            assert t[0] <= t[1] <= t[2], (cfg["id"], s)
            assert all(0 <= e.c03_value(x, VF) <= 100 for x in t)


def test_tco_sums_components_and_annual_costs():
    cfg = next(c for c in A["configs"] if c["id"] == "A4/AC-02")
    r = e.tco(A, cfg, "base", SC["base"], "base")
    parts = r["implementation_eur"] + r["fees_eur"] + r["hosting_eur"] + r["rpc_eur"] + r["maintenance_eur"]
    assert r["tco_eur"] == pytest.approx(parts)
    assert r["tco_eur"] == pytest.approx(r["implementation_eur"] + r["annual_y1_eur"] + r["annual_y2_eur"] + r["annual_y3_eur"])


def test_c05_low_not_above_high():
    for lo, hi in e.c05_values(G).values():
        assert 0 <= lo <= hi <= 100


def test_eu_labour_sensitivity_is_separate_and_dearer():
    cfg = next(c for c in A["configs"] if c["id"] == "A5/AC-02eq")
    base = e.tco(A, cfg, "base", SC["base"], "base")
    eu = e.tco(A, cfg, "base", SC["base"], "base", eu_labour=True)
    assert eu["level"] == "base_eu_labour"
    assert eu["tco_eur"] > base["tco_eur"]
    assert eu["hosting_eur"] == pytest.approx(base["hosting_eur"])
