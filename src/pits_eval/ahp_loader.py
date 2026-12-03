"""Minimal loader: AHP response CSV files -> criterion weights, using ahp.py.

Reads data/ahp_responses/*.csv (not template.csv). Columns: respondent_id, perspective, criterion_i,
criterion_j, intensity. Lines starting with '#' are ignored. Intensity is a Saaty value or a reciprocal
("5", "1/3", "0.2"); a value above 1 means criterion_i matters more than criterion_j.

    uv run python -m pits_eval.ahp_loader

Writes data/ahp-weights.csv. Respondents with CR above `max_cr` are listed as needing revision and are NOT
included in the group weights: revise the judgements with the respondent, never edit them here.
"""
from __future__ import annotations

import csv
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import yaml

from .ahp import aggregate_group, build_matrix, consistency, priority_vector

ROOT = Path(__file__).resolve().parents[2]


def criterion_ids(root: Path = ROOT) -> list[str]:
    with open(root / "config" / "criteria.yaml") as f:
        return [c["id"] for c in yaml.safe_load(f)["criteria"]]


def parse_intensity(text: str) -> float:
    value = float(Fraction(text.strip()))
    if not 1 / 9 - 1e-9 <= value <= 9 + 1e-9:
        raise ValueError(f"intensity {text!r} outside the Saaty range 1/9 to 9")
    return value


def read_responses(paths: list[Path], ids: list[str]) -> dict[str, dict]:
    """{respondent_id: {"perspective": str, "judgements": {(i, j): v}}} with i < j in criterion order."""
    index = {c: k for k, c in enumerate(ids)}
    out: dict[str, dict] = {}
    for path in paths:
        with open(path, newline="") as f:
            lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
        for row in csv.DictReader(lines):
            rid = row["respondent_id"].strip()
            ci, cj = row["criterion_i"].strip(), row["criterion_j"].strip()
            if ci not in index or cj not in index:
                raise ValueError(f"{rid}: unknown criterion in {ci!r}, {cj!r}")
            if ci == cj:
                raise ValueError(f"{rid}: {ci} compared with itself")
            v = parse_intensity(row["intensity"])
            i, j = index[ci], index[cj]
            if i > j:
                i, j, v = j, i, 1.0 / v
            entry = out.setdefault(rid, {"perspective": row["perspective"].strip(), "judgements": {}})
            if (i, j) in entry["judgements"]:
                raise ValueError(f"{rid}: pair {ids[i]} / {ids[j]} given twice")
            entry["judgements"][(i, j)] = v
    return out


def weights_from_responses(responses: dict[str, dict], ids: list[str], max_cr: float = 0.10) -> dict:
    """Individual weights and CR per respondent, and group weights from the accepted respondents."""
    if not responses:
        raise SystemExit("No AHP responses found: the AHP weights cannot be computed. Nothing was invented.")
    n = len(ids)
    individual, accepted = {}, []
    for rid, r in responses.items():
        if len(r["judgements"]) != n * (n - 1) // 2:
            raise ValueError(f"{rid}: {len(r['judgements'])} judgements, expected {n * (n - 1) // 2}")
        a = build_matrix(n, r["judgements"])
        w, _ = priority_vector(a)
        cr = consistency(a)["cr"]
        individual[rid] = {"perspective": r["perspective"], "weights": w, "cr": cr, "accepted": cr <= max_cr, "matrix": a}
        if cr <= max_cr:
            accepted.append(a)
    if not accepted:
        raise SystemExit(f"No respondent has CR <= {max_cr}: revise the judgements with the respondents first.")
    group, _ = priority_vector(aggregate_group(accepted))
    return {"individual": individual, "group": group, "n_accepted": len(accepted), "max_cr": max_cr}


def load_directory(root: Path = ROOT, max_cr: float = 0.10) -> dict:
    ids = criterion_ids(root)
    paths = sorted(p for p in (root / "data" / "ahp_responses").glob("*.csv") if p.name != "template.csv")
    result = weights_from_responses(read_responses(paths, ids), ids, max_cr)
    result["criteria"] = ids
    return result


def main() -> None:
    root = ROOT
    res = load_directory(root)
    ids = res["criteria"]
    with open(root / "data" / "ahp-weights.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["respondent_id", "perspective", "cr", "status"] + ids)
        for rid, r in res["individual"].items():
            w.writerow([rid, r["perspective"], round(r["cr"], 3), "accepted" if r["accepted"] else "needs revision"]
                       + [round(float(x), 4) for x in r["weights"]])
        w.writerow(["GROUP", f"geometric mean of {res['n_accepted']} accepted", "", "group"]
                   + [round(float(x), 4) for x in res["group"]])
    print(f"respondents: {len(res['individual'])}, accepted: {res['n_accepted']}; wrote data/ahp-weights.csv")
    sys.exit(0)


if __name__ == "__main__":
    main()
