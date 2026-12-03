"""M6 tests: eligibility tiers, weight sets, ranking mechanics (stub model) and, when the M3 files are filled,
invariants of the real reference run."""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from pits_eval import analysis as an
from pits_eval import economic as eco

ROOT = Path(__file__).resolve().parents[1]


def rows(*triples):
    return [{"candidate_id": c, "ec_id": e, "status": s} for c, e, s in triples]


def test_tiers_rule_set():
    r = rows(("X1", "EC-01", "Satisfied"), ("X1", "EC-02", "Satisfied"),
             ("X2", "EC-01", "Satisfied"), ("X2", "EC-02", "Conditionally satisfied"),
             ("X3", "EC-01", "Conditionally satisfied"), ("X3", "EC-02", "Undetermined"),
             ("X4", "EC-01", "Not satisfied"), ("X4", "EC-02", "Undetermined"))
    t = an.eligibility_tiers(r)
    assert [t[c]["tier"] for c in ("X1", "X2", "X3", "X4")] == ["confirmed", "conditional", "undetermined", "excluded"]
    assert t["A7"]["tier"] == "reference"
    assert an.ranked_set(t) == ["X1", "X2"]


def test_real_eligibility_matrix_has_no_confirmed_candidate():
    t = an.eligibility_tiers(an.read_csv(ROOT / "data" / "eligibility-candidates.csv"))
    assert {c: t[c]["tier"] for c in ("A1", "A2", "A3", "A4", "A5", "A6", "A7")} == {
        "A1": "conditional", "A2": "conditional", "A3": "conditional", "A4": "conditional",
        "A5": "undetermined", "A6": "conditional", "A7": "reference"}
    assert an.ranked_set(t) == ["A1", "A2", "A3", "A4", "A6"]


def test_weight_sets_are_valid_and_labelled_scenarios():
    spec = eco.load(ROOT / "config" / "weight_scenarios.yaml")
    ids = ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06"]
    w = an.weight_sets(spec, ids)
    assert set(w) == {"equal", "priority_security", "priority_verification_independence", "priority_cost",
                      "priority_performance", "priority_governance", "priority_maintainability"}
    assert np.allclose(w["equal"], 1 / 6)
    for name, v in w.items():
        assert v.sum() == pytest.approx(1.0)
    assert w["priority_cost"][2] == pytest.approx(spec["priority_share"])
    assert w["priority_cost"][0] == pytest.approx((1 - spec["priority_share"]) / 5)


class StubModel:
    configs = [{"id": "P/a", "platform": "P"}, {"id": "P/b", "platform": "P"}, {"id": "Q/a", "platform": "Q"},
               {"id": "R/a", "platform": "R"}]

    def vectors(self, scenario, horizon, variant):
        return {"P/a": np.array([60.0, 60.0]), "P/b": np.array([80.0, 50.0]), "Q/a": np.array([70.0, 70.0]),
                "R/a": np.array([90.0, 90.0])}


def test_best_configuration_and_ranking_skip_unranked_candidates():
    m = StubModel()
    tiers = {"P": {"tier": "conditional"}, "Q": {"tier": "conditional"}, "R": {"tier": "undetermined"}}
    w = np.array([0.5, 0.5])
    best = an.best_configs(m, w, m.vectors("base", 3, "mid"))
    assert best["P"][1] == pytest.approx(65.0) and best["P"][0] == "P/b"      # 0.5*80 + 0.5*50 beats 60
    case = an.run_case(m, tiers, w, "base", 3, "mid")
    assert case["Q"]["rank"] == 1 and case["P"]["rank"] == 2
    assert case["R"]["rank"] == "(1)"                 # would lead, but is not ranked: reported in brackets
    assert an.leader(case, tiers) == "Q"


def test_vary_weight_reused_for_priority_scenarios_keeps_others_equal():
    spec = eco.load(ROOT / "config" / "weight_scenarios.yaml")
    w = an.weight_sets(spec, ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06"])["priority_governance"]
    assert w[4] == pytest.approx(0.40) and np.allclose(np.delete(w, 4), 0.12)


def m3_ready():
    wl = eco.load(ROOT / "config" / "workload_scenarios.yaml")["scenarios"]
    vf = eco.load(ROOT / "config" / "value_functions.yaml")["quantitative"]["C-03"]
    return wl["base"]["institutions"] is not None and vf["best"] is not None


@pytest.mark.skipif(not m3_ready(), reason="M3 workload scenarios and value functions are not filled in")
def test_reference_run_invariants_on_real_data():
    model = an.Model(ROOT)
    tiers = an.eligibility_tiers(an.read_csv(ROOT / "data" / "eligibility-candidates.csv"))
    w = np.full(6, 1 / 6)
    cfg_rows, cand_rows, case = an.reference_tables(model, tiers, w)
    assert len(cfg_rows) == 17 and len(cand_rows) == 7
    for r in cfg_rows:
        assert 0 <= r["score_low"] <= r["score_mid"] <= r["score_high"] <= 100
    ranks = {r["candidate"]: r["rank"] for r in cand_rows}
    assert sorted(v for c, v in ranks.items() if c in {"A1", "A2", "A3", "A4", "A6"}) == [1, 2, 3, 4, 5]
    assert str(ranks["A5"]).startswith("(") and str(ranks["A7"]).startswith("(")   # reported, not ranked
    grid = an.full_grid(model, tiers, {"equal": w}, [1, 3, 5])
    assert len(grid) == 3 * 3 * len(an.VARIANTS) * 7
    # cheaper cost basis never lowers a candidate's score
    by = {(g["workload"], g["horizon"], g["variant"], g["candidate"]): g["score"] for g in grid}
    for sc in ("low", "base", "high"):
        for cand in ("A1", "A4"):
            assert by[(sc, 3, "tco_low", cand)] >= by[(sc, 3, "tco_high", cand)] - 1e-9
