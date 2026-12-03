"""M6: equal-weight MAVT with eligibility tiers, and the predefined sensitivity analyses.

Inputs: config/criteria.yaml, config/value_functions.yaml (M3), config/workload_scenarios.yaml (M3),
config/economic_assumptions.yaml and governance_ratings.yaml (M5), data/technical-criterion-values.csv (M4),
data/eligibility-candidates.csv, config/weight_scenarios.yaml. Reuses mcda.py, sensitivity.py and ahp.py (via ahp_loader).

    uv run python -m pits_eval.analysis            # equal-weight reference (not stakeholder-validated)
    uv run python -m pits_eval.analysis --ahp      # additionally uses genuine AHP weights from data/ahp_responses

No new scoring rule: values come from the M3 rubrics and value functions, weights are equal or supplied,
the score is the additive value S = sum(w_i v_i). Candidates are ranked by their best anchoring configuration.
"""
from __future__ import annotations

import copy
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from . import economic as eco
from .mcda import ranges_overlap, rank, score, score_bounds
from .sensitivity import equal_weights, vary_weight

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_CANDIDATE = "A7"          # comparative reference: reported beside the ranking, never ranked
# Variants of the value vector. mid = midpoint of every range (M3 ranking rule). tco_<level> = C-03 evaluated with
# every cost parameter at that level (low = cheapest), other criteria at their midpoint. tco_eu = base level with
# Dutch labour cost. all_lower / all_upper = every criterion at its lower / upper bound.
VARIANTS = ["mid", "tco_low", "tco_base", "tco_high", "tco_eu", "all_lower", "all_upper"]
COST_VARIANT_KEY = {"tco_low": "v_tco_low", "tco_base": "v_tco_base", "tco_high": "v_tco_high", "tco_eu": "v_tco_eu"}


# ---------------------------------------------------------------- inputs
def read_csv(path: Path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def eligibility_tiers(rows: list[dict], reference: str = REFERENCE_CANDIDATE) -> dict[str, dict]:
    """Tier per candidate from the platform-level eligibility matrix.

    confirmed = every criterion Satisfied; conditional = no Not satisfied or Undetermined, at least one
    Conditionally satisfied; undetermined = at least one Undetermined and none Not satisfied; excluded = any
    Not satisfied. The reference candidate is outside the screening.
    """
    by = defaultdict(list)
    for r in rows:
        by[r["candidate_id"]].append(r)
    out = {}
    for cand, rs in by.items():
        st = Counter(r["status"] for r in rs)
        if st["Not satisfied"]:
            tier = "excluded"
        elif st["Undetermined"]:
            tier = "undetermined"
        elif st["Conditionally satisfied"]:
            tier = "conditional"
        else:
            tier = "confirmed"
        out[cand] = {"tier": tier, "satisfied": st["Satisfied"], "conditional": st["Conditionally satisfied"],
                     "undetermined": st["Undetermined"], "not_satisfied": st["Not satisfied"],
                     "open": [f"{r['ec_id']} ({r['status']})" for r in rs if r["status"] != "Satisfied"]}
    out[reference] = {"tier": "reference", "satisfied": 0, "conditional": 0, "undetermined": 0,
                      "not_satisfied": 0, "open": []}
    return out


def weight_sets(spec: dict, ids: list[str], extra: dict[str, np.ndarray] | None = None) -> dict[str, np.ndarray]:
    n = len(ids)
    out = {spec["reference"]["id"]: equal_weights(n)}
    share = spec["priority_share"]
    for name, cid in spec["priority_scenarios"].items():
        out[f"priority_{name}"] = vary_weight(equal_weights(n), ids.index(cid), share)
    out.update(extra or {})
    return out


class Model:
    """Criterion value ranges per configuration, for a given workload, horizon and cost basis."""

    def __init__(self, root: Path = ROOT):
        self.root = root
        self.ids = [c["id"] for c in eco.load(root / "config" / "criteria.yaml")["criteria"]]
        self.assumptions = eco.load(root / "config" / "economic_assumptions.yaml")
        self.workload = eco.load(root / "config" / "workload_scenarios.yaml")["scenarios"]
        self.vf = eco.load(root / "config" / "value_functions.yaml")
        self.gov = eco.load(root / "config" / "governance_ratings.yaml")
        self.c05 = eco.c05_values(self.gov)
        self.tech = {r["config_id"]: r for r in read_csv(root / "data" / "technical-criterion-values.csv")}
        self.configs = self.assumptions["configs"]
        self._cache: dict = {}

    def c03_values(self, cfg: dict, scenario: str, horizon: int) -> dict[str, float]:
        key = (cfg["id"], scenario, horizon)
        if key not in self._cache:
            a = copy.deepcopy(self.assumptions)
            a["horizon_years"] = horizon
            sc = self.workload[scenario]
            val = {}
            for name, level, eu in [("v_tco_high", "high", False), ("v_tco_low", "low", False),
                                    ("v_tco_base", "base", False), ("v_tco_eu", "base", True)]:
                val[name] = eco.c03_value(eco.tco(a, cfg, scenario, sc, level, eu_labour=eu)["tco_eur"], self.vf)
            val["tco_base"] = eco.tco(a, cfg, scenario, sc, "base")["tco_eur"]
            self._cache[key] = val
        return self._cache[key]

    def ranges(self, cfg: dict, scenario: str, horizon: int) -> dict[str, tuple[float, float]]:
        """(lower, upper) value per criterion for one configuration."""
        t, c3 = self.tech[cfg["id"]], self.c03_values(cfg, scenario, horizon)
        c5 = self.c05[cfg["platform"]]
        out = {"C-01": (float(t["c01_low"]), float(t["c01_high"])), "C-02": (float(t["c02_low"]), float(t["c02_high"])),
               "C-03": (c3["v_tco_high"], c3["v_tco_low"]), "C-04": (float(t["c04_low"]), float(t["c04_high"])),
               "C-05": (c5[0], c5[1]), "C-06": (float(t["c06_low"]), float(t["c06_high"]))}
        return {k: out[k] for k in self.ids}

    def vectors(self, scenario: str, horizon: int, variant: str) -> dict[str, np.ndarray]:
        """Point value vector per configuration for one run."""
        res = {}
        for cfg in self.configs:
            rg = self.ranges(cfg, scenario, horizon)
            lo = np.array([rg[k][0] for k in self.ids])
            hi = np.array([rg[k][1] for k in self.ids])
            v = (lo + hi) / 2                                   # M3 rule: midpoint for ranking
            i3 = self.ids.index("C-03")
            c3 = self.c03_values(cfg, scenario, horizon)
            if variant == "all_lower":
                v = lo
            elif variant == "all_upper":
                v = hi
            elif variant in COST_VARIANT_KEY:
                v[i3] = c3[COST_VARIANT_KEY[variant]]
            elif variant != "mid":
                raise ValueError(variant)
            res[cfg["id"]] = v
        return res

    def bounds(self, scenario: str, horizon: int) -> dict[str, tuple[np.ndarray, np.ndarray]]:
        out = {}
        for cfg in self.configs:
            rg = self.ranges(cfg, scenario, horizon)
            out[cfg["id"]] = (np.array([rg[k][0] for k in self.ids]), np.array([rg[k][1] for k in self.ids]))
        return out


# ---------------------------------------------------------------- scoring
def best_configs(model: Model, weights: np.ndarray, vectors: dict[str, np.ndarray]) -> dict[str, tuple[str, float]]:
    """Per candidate: the configuration with the highest additive score, and that score."""
    best: dict[str, tuple[str, float]] = {}
    for cfg in model.configs:
        s = score(weights, vectors[cfg["id"]])
        p = cfg["platform"]
        if p not in best or s > best[p][1] + 1e-12:
            best[p] = (cfg["id"], s)
    return best


def ranked_set(tiers: dict[str, dict]) -> list[str]:
    return [c for c, t in tiers.items() if t["tier"] in ("confirmed", "conditional")]


def run_case(model: Model, tiers: dict, weights: np.ndarray, scenario: str, horizon: int, variant: str) -> dict:
    best = best_configs(model, weights, model.vectors(scenario, horizon, variant))
    members = ranked_set(tiers)
    order = rank({c: best[c][1] for c in members})
    pos = {c: k + 1 for k, c in enumerate(order)}
    out = {}
    for cand, (cfg_id, s) in best.items():
        if cand in pos:
            r = pos[cand]
        else:   # not ranked: report where it would stand among the ranked candidates
            r = f"({1 + sum(1 for c in members if best[c][1] > s)})"
        out[cand] = {"config": cfg_id, "score": s, "rank": r}
    return out


def contingencies(model: Model, tiers: dict, weights: np.ndarray, scenario="base", horizon=3) -> list[dict]:
    """Ranking of the ranked candidates when a family is removed by an unresolved institutional or legal decision.

    no_public_chain: A1 to A3 removed (for example GR 71/2019 localisation or holding crypto for gas ruled out).
    no_consortium: A4 and A6 removed (no consortium of independent operators can be formed, Q12).
    Same weights, values and rule; only the candidate set changes.
    """
    vec = model.vectors(scenario, horizon, "mid")
    best = best_configs(model, weights, vec)
    sets = {"all_ranked": ranked_set(tiers),
            "no_public_chain": [c for c in ranked_set(tiers) if c not in ("A1", "A2", "A3")],
            "no_consortium": [c for c in ranked_set(tiers) if c not in ("A4", "A6")]}
    out = []
    for name, members in sets.items():
        order = rank({c: best[c][1] for c in members})
        out.append({"contingency": name, "ranking": ">".join(order), "leader": order[0], "leader_config": best[order[0]][0],
                    "leader_score": round(best[order[0]][1], 1),
                    "margin_to_second": round(best[order[0]][1] - best[order[1]][1], 1) if len(order) > 1 else ""})
    return out


def leader(case: dict, tiers: dict) -> str:
    return min((c for c in case if tiers[c]["tier"] in ("confirmed", "conditional")), key=lambda c: case[c]["rank"])


# ---------------------------------------------------------------- analyses
def reference_tables(model: Model, tiers: dict, weights: np.ndarray, scenario="base", horizon=3):
    vec = model.vectors(scenario, horizon, "mid")
    bnd = model.bounds(scenario, horizon)
    case = run_case(model, tiers, weights, scenario, horizon, "mid")
    cfg_rows = []
    for cfg in model.configs:
        lo, hi = score_bounds(weights, *bnd[cfg["id"]])
        cfg_rows.append({"config_id": cfg["id"], "candidate": cfg["platform"], "tier": tiers[cfg["platform"]]["tier"],
                         **{k: round(float(x), 1) for k, x in zip(model.ids, vec[cfg["id"]])},
                         "score_mid": round(score(weights, vec[cfg["id"]]), 1), "score_low": round(lo, 1),
                         "score_high": round(hi, 1)})
    cand_rows = []
    lead = leader(case, tiers)
    lead_rng = score_bounds(weights, *bnd[case[lead]["config"]])
    for cand, c in sorted(case.items(), key=lambda kv: (str(kv[1]["rank"]).strip("()").zfill(3), kv[0])):
        rng = score_bounds(weights, *bnd[c["config"]])
        cand_rows.append({"candidate": cand, "tier": tiers[cand]["tier"], "rank": c["rank"], "best_config": c["config"],
                          "score_mid": round(c["score"], 1), "score_low": round(rng[0], 1), "score_high": round(rng[1], 1),
                          "overlaps_leader": ranges_overlap(rng, lead_rng) if cand != lead else "",
                          "open_eligibility": "; ".join(tiers[cand]["open"])})
    return cfg_rows, cand_rows, case


def overlap_matrix(model: Model, tiers: dict, weights: np.ndarray, scenario: str, horizon: int = 3) -> dict:
    """Definitive preferences: pairs of ranked candidates whose score ranges do not overlap."""
    bnd = model.bounds(scenario, horizon)
    case = run_case(model, tiers, weights, scenario, horizon, "mid")
    ranges = {c: score_bounds(weights, *bnd[v["config"]]) for c, v in case.items()}
    members = ranked_set(tiers)
    definitive = [(a, b) for a in members for b in members if a != b and ranges[a][0] > ranges[b][1]]
    return {"ranges": ranges, "definitive": definitive}


def full_grid(model: Model, tiers: dict, wsets: dict[str, np.ndarray], horizons: list[int]) -> list[dict]:
    rows = []
    for wname, w in wsets.items():
        for scenario in model.workload:
            for h in horizons:
                for variant in VARIANTS:
                    case = run_case(model, tiers, w, scenario, h, variant)
                    for cand, c in case.items():
                        rows.append({"weights": wname, "workload": scenario, "horizon": h, "variant": variant,
                                     "candidate": cand, "config": c["config"], "score": round(c["score"], 2),
                                     "rank": c["rank"]})
    return rows


def oat_sweep(model: Model, tiers: dict, base_weights: np.ndarray, spec: dict, scenario="base", horizon=3):
    vec = model.vectors(scenario, horizon, "mid")
    steps = np.linspace(spec["min"], spec["max"], spec["steps"])
    rows, reversals = [], []
    for i, cid in enumerate(model.ids):
        prev, prev_w = None, None
        for s in steps:
            w = vary_weight(base_weights, i, float(s))
            best = best_configs(model, w, vec)
            order = rank({c: best[c][1] for c in ranked_set(tiers)})
            rows.append({"criterion": cid, "weight": round(float(s), 3), "leader": order[0],
                         "leader_config": best[order[0]][0], "ranking": ">".join(order)})
            if prev is not None and order[0] != prev:
                reversals.append({"criterion": cid, "from_weight": round(prev_w, 3), "to_weight": round(float(s), 3),
                                  "leader_before": prev, "leader_after": order[0]})
            prev, prev_w = order[0], float(s)
    return rows, reversals


def stability(grid: list[dict], tiers: dict) -> tuple[list[dict], list[dict]]:
    """Leader and top-2 shares by dimension level, and pairwise rank-order shares."""
    runs = defaultdict(dict)
    for r in grid:
        runs[(r["weights"], r["workload"], r["horizon"], r["variant"])][r["candidate"]] = r["rank"]
    members = ranked_set(tiers)
    dims = {"weights": 0, "workload": 1, "horizon": 2, "variant": 3}
    out = []
    groups = [("all", "ALL", None)] + [(dim, lv, k) for dim, k in dims.items()
                                      for lv in sorted({key[k] for key in runs}, key=str)]
    for dim, lv, k in groups:
        if True:
            sel = [rk for key, rk in runs.items() if k is None or key[k] == lv]
            for cand in members:
                out.append({"dimension": dim, "level": lv, "candidate": cand, "runs": len(sel),
                            "leader_share": round(sum(1 for rk in sel if rk[cand] == 1) / len(sel), 3),
                            "top2_share": round(sum(1 for rk in sel if rk[cand] <= 2) / len(sel), 3),
                            "mean_rank": round(float(np.mean([rk[cand] for rk in sel])), 2)})
    allruns = list(runs.values())
    pairs = []
    for a in members:
        for b in members:
            if a < b:
                share = sum(1 for rk in allruns if rk[a] < rk[b]) / len(allruns)
                pairs.append({"candidate_a": a, "candidate_b": b, "share_a_above_b": round(share, 3),
                              "minority_share": round(min(share, 1 - share), 3), "rank_reversal": 0 < share < 1})
    return out, pairs


def write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def run(root: Path = ROOT, use_ahp: bool = False) -> dict:
    model = Model(root)
    spec = eco.load(root / "config" / "weight_scenarios.yaml")
    for name, sc in model.workload.items():
        if sc.get("institutions") is None:
            raise SystemExit("config/workload_scenarios.yaml has no scenario values: add the M3 files first.")
    tiers = eligibility_tiers(read_csv(root / "data" / "eligibility-candidates.csv"))
    extra, tag, ref_w = {}, "equal", equal_weights(len(model.ids))
    if use_ahp:
        from .ahp_loader import load_directory
        res = load_directory(root)
        ref_w, tag = np.asarray(res["group"]), "ahp"
        extra["ahp_group"] = ref_w
        for rid, r in res["individual"].items():
            if r["accepted"]:
                extra[f"respondent_{rid}"] = np.asarray(r["weights"])
    wsets = weight_sets(spec, model.ids, extra)
    ref_label = "ahp_group" if use_ahp else spec["reference"]["id"]
    cfg_rows, cand_rows, ref_case = reference_tables(model, tiers, ref_w)
    status = ("AHP group weights from genuine stakeholder responses" if use_ahp else spec["reference"]["label"])
    for r in cfg_rows + cand_rows:
        r["weights_status"] = status
    grid = full_grid(model, tiers, wsets, spec["horizons"])
    stab, pairs = stability(grid, tiers)
    oat, reversals = oat_sweep(model, tiers, ref_w, spec["oat"])
    cont = []
    for wname, w in wsets.items():
        cont += [{"weights": wname, **c} for c in contingencies(model, tiers, w)]
    out = root / "data"
    write_csv(out / f"mcda-{tag}-configs.csv", cfg_rows)
    write_csv(out / f"mcda-{tag}-candidates.csv", cand_rows)
    write_csv(out / f"mcda-{tag}-sensitivity-runs.csv", grid)
    write_csv(out / f"mcda-{tag}-stability.csv", stab)
    write_csv(out / f"mcda-{tag}-pairs.csv", pairs)
    write_csv(out / f"mcda-{tag}-oat.csv", oat)
    write_csv(out / f"mcda-{tag}-contingencies.csv", cont)
    if reversals:
        write_csv(out / f"mcda-{tag}-oat-reversals.csv", reversals)
    return {"tiers": tiers, "cand_rows": cand_rows, "stability": stab, "pairs": pairs, "reversals": reversals, "contingencies": cont,
            "ref_label": ref_label, "tag": tag, "model": model, "wsets": wsets, "spec": spec}


def main() -> None:
    res = run(use_ahp="--ahp" in sys.argv)
    print(f"weights: {res['ref_label']} | tag: {res['tag']}")
    for r in res["cand_rows"]:
        print(f"{r['candidate']:3} {r['tier']:12} rank {str(r['rank']):4} {r['best_config']:16} "
              f"{r['score_mid']:5.1f} [{r['score_low']:5.1f}, {r['score_high']:5.1f}]")
    allrows = [r for r in res["stability"] if r["dimension"] == "all"]
    print("stability over all runs (leader share / top-2 share / mean rank):")
    for r in allrows:
        print(f"  {r['candidate']}: {r['leader_share']:.3f} / {r['top2_share']:.3f} / {r['mean_rank']:.2f}  ({r['runs']} runs)")
    print("leader changes in the one-at-a-time sweep:", res["reversals"] or "none")
    sys.exit(0)


if __name__ == "__main__":
    main()
