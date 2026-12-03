"""C-03 three-year TCO and C-05 criterion values (M5).

Reads config/economic_assumptions.yaml, config/workload_scenarios.yaml, config/value_functions.yaml
(C-03 breakpoints) and config/governance_ratings.yaml. No weights, no ranking.

    uv run python -m pits_eval.economic
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import yaml

from pits_eval.value_functions import lower_is_better

ROOT = Path(__file__).resolve().parents[2]
LEVELS = ("low", "base", "high")
SCENARIOS = ("low", "base", "high")
PUBLIC = {"A1", "A2", "A3"}


def load(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs)


def annual_volumes(scenario: dict, years: int) -> list[float]:
    """Documents registered in each year: V0 x (1 + growth)^(year - 1)."""
    v0 = scenario["institutions"] * scenario["documents_per_institution_per_year"]
    g = scenario["annual_growth"]
    return [v0 * (1 + g) ** y for y in range(years)]


def labour_rate(a: dict, level: str) -> float:
    """EUR per person-day: Indonesian average (low), senior (base) and upper-range (high) software engineer pay."""
    months = a["working_days_per_year"] / 12
    return a["labour"]["idr_per_month"][level] / a["fx"]["eur_idr"] / months


def labour_rate_eu(a: dict) -> float:
    """Sensitivity only: Dutch hourly labour cost times hours per day."""
    return a["labour"]["eur_per_hour_eu"] * a["hours_per_day"]


def gas_price_gwei(a: dict, level: str) -> float:
    e = a["fees"]["ethereum"]["gas_price_gwei"]
    if level == "low":
        return e["low"]
    return mean(e["base_months_2025_jan_to_nov"] if level == "base" else e["high_months_2024"])


def tx_fee_eur(a: dict, platform: str, gas: float, level: str) -> float:
    f = a["fees"]
    if platform == "A1":
        return gas * 1e-9 * gas_price_gwei(a, level) * f["ethereum"]["eth_eur"][level]
    if platform == "A2":
        return f["base"]["usd_per_21000_gas_tx"][level] * gas / 21000 / a["fx"]["eur_usd"]
    if platform == "A3":
        p = f["polygon"]
        return gas * 1e-9 * p["gas_price_gwei"][level] * p["pol_usd"][level] / a["fx"]["eur_usd"]
    return 0.0  # A4, A5 (private chain, gas price 0), A7 (no chain)


def vm_eur_per_year(a: dict, level: str, small: bool = False) -> float:
    h = a["hosting"]
    usd_h = h["small_vm_usd_per_hour"] if small else h["vm_usd_per_hour"][level]
    return usd_h * h["hours_per_year"] * h["overhead_factor"][level] / a["fx"]["eur_usd"]


def fees_by_year(a: dict, cfg: dict, volumes: list[float], level: str) -> tuple[float, list[float]]:
    """(one-off fees in year 0, fees in each year)."""
    g, p, pat = a["gas_units"], cfg["platform"], cfg["pattern"]
    if pat == "ac01":
        return 0.0, [n * tx_fee_eur(a, p, g["ac01_anchor"], level) for n in volumes]
    if pat == "ac02":
        one = tx_fee_eur(a, p, g["ac02_deploy_plus_registrar"], level)
        return one, [n * tx_fee_eur(a, p, g["ac02_register"], level) for n in volumes]
    if pat == "ac03":
        w = a["anchoring"]["ac03_window_days"][level]
        return 0.0, [min(365 / w, n) * tx_fee_eur(a, p, g["ac03_root"], level) for n in volumes]
    if pat in ("a6_ac01", "a6_ac03"):  # checkpoints go to Ethereum; the Besu registry itself is free of gas cost
        gas = g["ac01_anchor"] if pat == "a6_ac01" else g["ac03_root"]
        k = a["anchoring"]["a6_checkpoints_per_year"][level]
        return 0.0, [k * tx_fee_eur(a, "A1", gas, level) for _ in volumes]
    return 0.0, [0.0 for _ in volumes]


def tco(a: dict, cfg: dict, scenario_name: str, scenario: dict, level: str, eu_labour: bool = False) -> dict:
    li = LEVELS.index(level)
    years = a["horizon_years"]
    vols = annual_volumes(scenario, years)
    p, ac = cfg["platform"], cfg["anchoring"]
    rate = labour_rate_eu(a) if eu_labour else labour_rate(a, level)
    impl_days = a["effort"]["platform"][p]["implementation"][li] + a["effort"]["anchoring"][ac]["implementation"][li]
    mnt_days = a["effort"]["platform"][p]["maintenance"][li] + a["effort"]["anchoring"][ac]["maintenance"][li]
    implementation = impl_days * rate
    maintenance_y = mnt_days * rate
    nodes = a["nodes"].get(p, [0, 0, 0])[li]
    hosting_y = nodes * vm_eur_per_year(a, level)
    if cfg["pattern"] in ("ac03", "a6_ac03") and p != "A7":
        hosting_y += a["batcher_small_vm"][li] * vm_eur_per_year(a, level, small=True)
    if p in PUBLIC:
        rpc_y = a["rpc"]["usd_per_year"][scenario_name][level] / a["fx"]["eur_usd"]
    elif p == "A6":
        rpc_y = a["rpc"]["a6_usd_per_year"][level] / a["fx"]["eur_usd"]
    else:
        rpc_y = 0.0
    one_off_fee, fee_y = fees_by_year(a, cfg, vols, level)
    annual = [fee_y[y] + hosting_y + rpc_y + maintenance_y for y in range(years)]
    total = implementation + one_off_fee + sum(annual)
    return {
        "config_id": cfg["id"], "scenario": scenario_name, "level": "base_eu_labour" if eu_labour else level,
        "implementation_eur": implementation, "fees_eur": one_off_fee + sum(fee_y),
        "hosting_eur": hosting_y * years, "rpc_eur": rpc_y * years, "maintenance_eur": maintenance_y * years,
        "annual_y1_eur": annual[0], "annual_y2_eur": annual[1] if years > 1 else 0.0,
        "annual_y3_eur": annual[2] if years > 2 else 0.0,
        "tco_eur": total,
    }


def c03_value(tco_eur: float, vf: dict) -> float:
    c = vf["quantitative"]["C-03"]
    if c["best"] is None or c["worst"] is None:
        raise SystemExit("config/value_functions.yaml has no C-03 breakpoints: add the M3 files first.")
    return lower_is_better(tco_eur, c["best"], c["worst"])


def c05_values(g: dict) -> dict[str, tuple[float, float]]:
    """Per platform: mean of the indicator values at the low and at the high rating."""
    lv = {k: v for k, v in g["levels"].items()}
    out = {}
    for cand, ind in g["platform"].items():
        lows = [lv[f"L{r[0]}"] for r in ind.values()]
        highs = [lv[f"L{r[1]}"] for r in ind.values()]
        out[cand] = (mean(lows), mean(highs))
    return out


def run(root: Path = ROOT, workload: Path | None = None, vf_path: Path | None = None) -> None:
    a = load(root / "config" / "economic_assumptions.yaml")
    wl = load(workload or root / "config" / "workload_scenarios.yaml")
    vf = load(vf_path or root / "config" / "value_functions.yaml")
    g = load(root / "config" / "governance_ratings.yaml")
    for name in SCENARIOS:
        if wl["scenarios"][name].get("institutions") is None:
            raise SystemExit("config/workload_scenarios.yaml has no scenario values: add the M3 files first.")
    rows = [tco(a, cfg, s, wl["scenarios"][s], lv) for cfg in a["configs"] for s in SCENARIOS for lv in LEVELS]
    rows += [tco(a, cfg, s, wl["scenarios"][s], "base", eu_labour=True) for cfg in a["configs"] for s in SCENARIOS]
    out = root / "data"
    with open(out / "economic-tco.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        keys = list(rows[0])
        w.writerow(keys)
        for r in rows:
            w.writerow([r[k] if isinstance(r[k], str) else round(r[k], 2) for k in keys])
    c05 = c05_values(g)
    by = {(r["config_id"], r["scenario"], r["level"]): r["tco_eur"] for r in rows}
    with open(out / "economic-criterion-values.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["config_id", "scenario", "c03_low", "c03_base", "c03_high", "c05_low", "c05_high"])
        for cfg in a["configs"]:
            lo5, hi5 = c05[cfg["platform"]]
            for s in SCENARIOS:
                t = {lv: by[(cfg["id"], s, lv)] for lv in LEVELS}
                w.writerow([cfg["id"], s, round(c03_value(t["high"], vf), 1), round(c03_value(t["base"], vf), 1),
                            round(c03_value(t["low"], vf), 1), round(lo5, 1), round(hi5, 1)])
    print(f"tco rows: {len(rows)} | criterion rows: {len(a['configs']) * len(SCENARIOS)}")


if __name__ == "__main__":
    run()
    sys.exit(0)
