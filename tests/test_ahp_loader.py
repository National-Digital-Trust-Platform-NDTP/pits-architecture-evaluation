"""AHP loader tests on synthetic responses only: no stakeholder preference is used or implied."""
import itertools

import numpy as np
import pytest

from pits_eval.ahp_loader import parse_intensity, read_responses, weights_from_responses

IDS = ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06"]
HEADER = "respondent_id,perspective,criterion_i,criterion_j,intensity\n"


def write(path, rid, weights, flip=False, perturb=None):
    lines = ["# comment line that must be ignored\n", HEADER]
    for i, j in itertools.combinations(range(6), 2):
        v = weights[i] / weights[j]
        if perturb and (i, j) in perturb:
            v = perturb[(i, j)]
        a, b = (IDS[i], IDS[j]) if not flip else (IDS[j], IDS[i])
        lines.append(f"{rid},test,{a},{b},{v if not flip else 1 / v}\n")
    path.write_text("".join(lines))


def test_parse_intensity_forms_and_range():
    assert parse_intensity("3") == 3.0
    assert parse_intensity("1/3") == pytest.approx(1 / 3)
    assert parse_intensity("0.5") == 0.5
    with pytest.raises(ValueError):
        parse_intensity("12")


def test_consistent_response_recovers_weights_and_orientation(tmp_path):
    w = np.array([0.30, 0.25, 0.20, 0.10, 0.10, 0.05])
    write(tmp_path / "a.csv", "R1", w)
    write(tmp_path / "b.csv", "R2", w, flip=True)       # criterion order reversed in the file
    res = weights_from_responses(read_responses([tmp_path / "a.csv", tmp_path / "b.csv"], IDS), IDS)
    assert res["n_accepted"] == 2
    assert np.allclose(res["group"], w / w.sum(), atol=1e-6)
    assert all(r["cr"] < 1e-6 for r in res["individual"].values())


def test_inconsistent_respondent_is_flagged_and_excluded(tmp_path):
    w = np.array([0.30, 0.25, 0.20, 0.10, 0.10, 0.05])
    write(tmp_path / "a.csv", "R1", w)
    write(tmp_path / "b.csv", "R2", w, perturb={(0, 5): 1 / 9, (1, 4): 1 / 9, (2, 3): 9})
    res = weights_from_responses(read_responses([tmp_path / "a.csv", tmp_path / "b.csv"], IDS), IDS)
    assert res["individual"]["R1"]["accepted"] and not res["individual"]["R2"]["accepted"]
    assert res["n_accepted"] == 1


def test_incomplete_duplicate_and_unknown_inputs_are_rejected(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text(HEADER + "R1,t,C-01,C-02,3\n")
    with pytest.raises(ValueError):
        weights_from_responses(read_responses([p], IDS), IDS)          # 1 of 15 judgements
    p.write_text(HEADER + "R1,t,C-01,C-02,3\nR1,t,C-02,C-01,2\n")
    with pytest.raises(ValueError):
        read_responses([p], IDS)                                        # same pair twice
    p.write_text(HEADER + "R1,t,C-01,C-09,3\n")
    with pytest.raises(ValueError):
        read_responses([p], IDS)                                        # unknown criterion


def test_no_responses_gives_no_weights(tmp_path):
    p = tmp_path / "empty.csv"
    p.write_text("# only comments\n" + HEADER)
    with pytest.raises(SystemExit):
        weights_from_responses(read_responses([p], IDS), IDS)
