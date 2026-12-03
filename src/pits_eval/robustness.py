"""Predefined M3 checks that analysis.py does not run (docs/evaluation-specification.md section 5):
weakest-link aggregation for C-01 and C-02, C-03 breakpoint shifts, and the comparison of the three
anchoring configurations of A1. Also recomputes C-01, C-02 and C-06 from config/technical_ratings.yaml
and compares them with data/technical-criterion-values.csv (C-04 is not recomputed here).

Run: PYTHONPATH=src uv run python -m pits_eval.robustness
Writes data/mcda-robustness.csv and data/mcda-a1-configurations.csv.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import analysis as an
from . import economic as eco
from .sensitivity import vary_weight

ROOT = Path(__file__).resolve().parents[2]
LEVEL = 25.0
SHIFTS = [-0.50, -0.25, 0.25, 0.50]


def _pair(a, b, fn):
    return (fn(a[0], b[0]), fn(a[1], b[1]))


def tech_from_ratings(ratings: dict, aggregation: str = "mean") -> dict[str, dict]:
    """C-01, C-02 and C-06 bounds per configuration under the M4 rules (S3, V1, V3, V4 = lower of platform and AC part;
    A6 uses its configuration values for V1, V3, V4). aggregation: 'mean' (M3 rule) or 'min' (weakest link, C-01 and C-02 only)."""
    plat = ratings["platform"]
    out = {}
    for c in ratings["configs"]:
        p, g = plat[c["cand"]], (lambda k, c=c: tuple(c[k]))
        r = lambda k, p=p: (p[k][0], p[k][1])
        s3 = _pair(r("S3p"), g("S3a"), min)
        if c["mode"] == "direct":
            v1, v3, v4 = g("V1"), g("V3"), g("V4")
        else:
            v1, v3 = _pair(r("V1p"), g("V1a"), min), _pair(r("V3p"), g("V3a"), min)
            v4 = _pair(r("V4"), g("V4a"), min)
        sec, ver = [r("S1"), r("S2"), s3], [v1, r("V2"), v3, v4]
        mean = lambda xs: tuple(LEVEL * sum(x[i] for x in xs) / len(xs) for i in (0, 1))
        low = lambda xs: tuple(LEVEL * min(x[i] for x in xs) for i in (0, 1))
        agg = mean if aggregation == "mean" else low
        c6 = mean([g("M1"), g("M2"), g("M3"), r("M4")])
        c1, c2 = agg(sec), agg(ver)
        out[c["id"]] = {"c01_low": c1[0], "c01_high": c1[1], "c02_low": c2[0], "c02_high": c2[1],
                        "c06_low": c6[0], "c06_high": c6[1]}
    return out


def recompute_matches(root: Path, tol: float = 0.1) -> list[str]:
    ratings = eco.load(root / "config" / "technical_ratings.yaml")
    rec = tech_from_ratings(ratings)
    csv_rows = {r["config_id"]: r for r in an.read_csv(root / "data" / "technical-criterion-values.csv")}
    bad = []
    for cid, vals in rec.items():
        for k, v in vals.items():
            if abs(float(csv_rows[cid][k]) - v) > tol:
                bad.append(f"{cid} {k}: csv {csv_rows[cid][k]} vs recomputed {v:.1f}")
    return bad


def _variant_model(root: Path, kind: str, shift: float = 0.0) -> an.Model:
    m = an.Model(root)
    if kind == "weakest_link":
        for cid, vals in tech_from_ratings(eco.load(root / "config" / "technical_ratings.yaml"), "min").items():
            m.tech[cid].update({k: vals[k] for k in ("c01_low", "c01_high", "c02_low", "c02_high")})
    elif kind == "breakpoints":
        q = m.vf["quantitative"]["C-03"]
        q["best"], q["worst"] = q["best"] * (1 + shift), q["worst"] * (1 + shift)
    return m


def _summary(model: an.Model, tiers: dict, wsets: dict, horizons: list[int], ref_w: np.ndarray) -> dict:
    grid = an.full_grid(model, tiers, wsets, horizons)
    stab, _ = an.stability(grid, tiers)
    share = {r["candidate"]: r["leader_share"] for r in stab if r["dimension"] == "all"}
    cfg_rows, cand_rows, _ = an.reference_tables(model, tiers, ref_w)
    rank_order = [r for r in sorted((r for r in cand_rows if str(r["rank"]).isdigit()), key=lambda r: int(r["rank"]))]
    a1 = next(r for r in cand_rows if r["candidate"] == "A1")
    return {"ranking": ">".join(r["candidate"] for r in rank_order), "a1_config": a1["best_config"],
            "a1_score": a1["score_mid"], "leader_share": share}


def run(root: Path = ROOT) -> None:
    spec = eco.load(root / "config" / "weight_scenarios.yaml")
    tiers = an.eligibility_tiers(an.read_csv(root / "data" / "eligibility-candidates.csv"))
    base = an.Model(root)
    wsets = an.weight_sets(spec, base.ids, None)
    ref_w = wsets[spec["reference"]["id"]]
    bad = recompute_matches(root)
    print("M4 recompute (C-01, C-02, C-06) vs data/technical-criterion-values.csv:", "all match" if not bad else bad)

    settings = [("reference", "mean aggregation, breakpoints 5,000 and 150,000", base)]
    settings.append(("weakest_link", "minimum of indicators for C-01 and C-02", _variant_model(root, "weakest_link")))
    for s in SHIFTS:
        settings.append(("breakpoints", f"C-03 breakpoints shifted {s:+.0%}", _variant_model(root, "breakpoints", s)))
    rows = []
    for check, label, m in settings:
        s = _summary(m, tiers, wsets, spec["horizons"], ref_w)
        rows.append({"check": check, "setting": label, "equal_weight_ranking": s["ranking"], "a1_best_config": s["a1_config"],
                     "a1_score": s["a1_score"], **{f"leader_share_{c}": v for c, v in sorted(s["leader_share"].items())}})
        print(f"{label:55s} {s['ranking']:14s} A1 {s['a1_config']} {s['a1_score']}  leader shares {s['leader_share']}")
    an.write_csv(root / "data" / "mcda-robustness.csv", rows)

    # A1: AC-01 versus AC-02 and AC-03
    cfgs = ["A1/AC-01", "A1/AC-02", "A1/AC-03"]
    out = []
    for wname, w in wsets.items():
        for scenario in base.workload:
            for h in spec["horizons"]:
                v, bnd = base.vectors(scenario, h, "mid"), base.bounds(scenario, h)
                sc = {c: float(v[c] @ w) for c in cfgs}
                lo = {c: float(bnd[c][0] @ w) for c in cfgs}
                hi = {c: float(bnd[c][1] @ w) for c in cfgs}
                out.append({"weights": wname, "workload": scenario, "horizon": h,
                            **{f"{c}": round(sc[c], 1) for c in cfgs},
                            "best": max(sc, key=sc.get),
                            "AC-01_minus_AC-02": round(sc[cfgs[0]] - sc[cfgs[1]], 1),
                            "AC-01_minus_AC-03": round(sc[cfgs[0]] - sc[cfgs[2]], 1),
                            "AC-01_vs_AC-02_definitive": lo[cfgs[0]] > hi[cfgs[1]] or lo[cfgs[1]] > hi[cfgs[0]]})
    an.write_csv(root / "data" / "mcda-a1-configurations.csv", out)
    ref = [r for r in out if r["weights"] == spec["reference"]["id"] and r["workload"] == "base" and r["horizon"] == 3][0]
    print("A1 configurations, equal weights, base, 3 years:", {c: ref[c] for c in cfgs})
    v = base.vectors("base", 3, "mid")
    for other in cfgs[1:]:
        for i, cid in enumerate(base.ids):
            hit = next((round(float(x), 2) for x in np.arange(0.01, 0.951, 0.01)
                        if v[other] @ vary_weight(ref_w, i, float(x)) > v[cfgs[0]] @ vary_weight(ref_w, i, float(x))), None)
            print(f"  {other} overtakes AC-01 when the {cid} weight reaches: {hit if hit is not None else 'never (up to 0.95)'}")
    print("  AC-01 versus AC-02 across weights, workloads and horizons: AC-01 best in "
          f"{sum(1 for r in out if r['best'] == cfgs[0])} of {len(out)}; definitive in {sum(1 for r in out if r['AC-01_vs_AC-02_definitive'])}")


def main() -> None:
    run()


if __name__ == "__main__":
    main()
