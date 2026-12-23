"""Tests for the nonmedical exploratory check added after Stage 1."""

from __future__ import annotations

import pytest

from . import DATA, MODELS, Row, digest
from .local_write import counts, hook, score
from .request import validate


def test_added_check_uses_frozen_grid_and_leaves_original_tables_alone() -> None:
    assert digest(DATA / "stage1.csv") == "c35ffa6c2505fb32dbc7f75fdc3538215f451086432e58f24724bfc0cbb89c7f"
    assert digest(DATA / "raw/51444093595/receipt.json") == (
        "0a8edaba52de028050c1f76e8aab152454471dc51616693fb153c7566c32d012")
    assert digest(DATA / "stage0.csv") == "a4283cc812ed7158f57c3b09250a8b7f64c57d0df20c12d9973d520454c588ac"
    job = dict(label="local", kind="local-write", group="calibration", items=["01", "12"], model=MODELS[0], minutes=20)
    config = dict(status="exploratory", request="added", jobs=[job])
    # Check only the schedule here. A full request also requires the exact pre-run checkout.
    from .request import check_tasks, matrix

    assert len(matrix(config, 0)) == 1
    check_tasks(config["jobs"])
    for invalid in ([], ["13"], ["0"], ["01", "01"]):
        with pytest.raises(ValueError):
            matrix(dict(config, jobs=[dict(job, items=invalid)]), 0)
    with pytest.raises(ValueError):
        check_tasks([job, dict(job, label="second")])
    with pytest.raises(ValueError):
        validate(dict(config, jobs=[dict(job, kind="calibrate", items=[])]))


def test_one_direction_one_position_separate_trajectories() -> None:
    torch = pytest.importorskip("torch")
    x = torch.arange(24).reshape(2, 3, 4).float()
    clean = x.clone()
    donor = torch.tensor([[30., 40., 19., 27.]], dtype=torch.float64)
    unit = torch.tensor([[0.6, 0.8, 0., 0.]], dtype=torch.float64)
    q = torch.eye(4, dtype=torch.float64)[:, [0, 3]]
    log: Row = {}
    edit = hook(1, donor, unit, q, 1., log)
    out = edit(x)
    assert torch.equal(clean, x)
    assert torch.equal(out[:, [0, 2]], x[:, [0, 2]])
    assert torch.equal(out[1, 1, [0, 2, 3]], x[1, 1, [0, 2, 3]])
    assert log["plain"]["after"] == pytest.approx(log["plain"]["donor"])
    assert log["protected"]["max_overlap"] == 0
    for row in (0, 1):
        need = float((donor[0] - x[row, 1].double()) @ unit[0])
        assert float(out[row, 1, 1]-x[row, 1, 1]) == pytest.approx(0.8 * need)
    assert torch.equal(out[0, 1, 2:], x[0, 1, 2:])


def test_count_an_arbitrary_leader_change_separately_from_success() -> None:
    def point(index: int, margin: float) -> Row:
        return dict(first=dict(id=index), margin=margin)
    outcomes = dict(original=point(2, -4), donor=point(3, 4), plain=point(3, 6), protected=point(5, -3))
    row = dict(outcomes=outcomes, token_ids=[0, 1, 2, 3])
    good = score(row, "plain")
    assert good["expected_to_desired"] and good["share"] == 1.25
    other = score(row, "protected")
    assert other["any_change"] and not other["changed_to_desired"] and other["share"] == .125
    outcomes["original"] = point(3, 5)
    reversed_gap = score(row, "plain")
    assert reversed_gap["new_first"] and not reversed_gap["any_change"] and reversed_gap["share"] is None
    totals = counts([good, other, reversed_gap])
    assert totals["n"] == 3 and totals["positive_gaps"] == 2
    assert totals["both_text_answers_correct"] == 2 and totals["switches_when_both_correct"] == 1
    assert totals["any_change"] == 2 and totals["changed_to_desired"] == 1
    assert totals["median_share"] == totals["pooled_share"] == .6875
    assert counts([reversed_gap])["mean_share"] is None


def test_added_check_recomputes_from_probabilities_and_exact_leaders() -> None:
    import math
    from statistics import median

    from .local_write import analyze
    from .report import csv_data

    rows, result = analyze()
    assert len(rows) == 72 and csv_data(rows) == (DATA / "calibration_write.csv").read_bytes()
    for version in ("plain", "protected"):
        cases = [r for r in rows if r["version"] == version]
        assert len({(r["model"], r["id"]) for r in cases}) == len(cases) == 36
        counts_all = result["all_models"][version]
        shares = []
        for r in cases:
            initial, donor, edited = (math.log(r[f"{arm}_new_p"] / r[f"{arm}_old_p"])
                                      for arm in ("original", "donor", "edited"))
            assert r["timing"] == "added after Stage 1"
            assert donor > initial
            shares.append((edited - initial) / (donor - initial))
            assert r["share"] == pytest.approx(shares[-1])
        assert counts_all["median_share"] == pytest.approx(median(shares))
        assert counts_all["any_change"] == sum(r["original_leader"] != r["edited_leader"] for r in cases)
        assert counts_all["changed_to_desired"] == sum(
            r["original_leader"] != r["edited_leader"] == r["new_answer"] for r in cases)
