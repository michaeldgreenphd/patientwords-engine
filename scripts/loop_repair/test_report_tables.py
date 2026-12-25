"""Offline checks of joined exploratory measurements and lens display arrays."""

from itertools import islice

import pytest

from .artifacts import csv_bytes
from .effects import ARMS
from .report_copy import copies
from .report_tables import facts, identify, joined, pathways, reciprocity, series_rows, summaries
from .trajectory import observed


def test_within_batch_joins_include_every_arm() -> None:
    meta, rows = facts("fact_plan")
    assert len(rows) == meta["checks"]["comparisons"] == 12 * 56
    assert meta["settings"][0]["hits"] == sum(r["donor_target_switch"] for r in rows
                                                if r["setting"] == meta["settings"][0]["setting"])
    assert all(r["self_word"] == r["base_everyday_word"] for r in rows)
    assert all(all(r[a + "_share"] is None for a in ARMS) for r in rows if (r["gap"] or 0) <= 0)
    assert csv_bytes(3, identify("calibration", rows)).count(b"exploratory") >= len(rows)
    with pytest.raises(ValueError):
        identify("trial", [dict(kind="calibration")])


def test_check_extension_and_reject_mixed_controls() -> None:
    first = list(islice(copies("fact_plan"), 5))
    b = [dict(r, endpoint="continuation") for r in first]
    b[0]["first_id"] += 1
    assert pathways(first + b) == dict(extended_arms=5, identical_first_id=4, same_seed=5,
                                       nonrandom=4, identical_nonrandom=3)
    b[-1]["seed"] += 1
    assert pathways(first + b)["same_seed"] == 4
    b[-1]["seed"] -= 1
    assert len(list(joined(first + b))) == len(summaries(first + b)) == 2
    with pytest.raises(ValueError):
        list(joined(first[:-1]))
    with pytest.raises(ValueError):
        list(joined(first[1:] + first[:1]))
    with pytest.raises(ValueError):
        list(joined(first[:4] + [dict(first[-1], run=0)]))
    with pytest.raises(ValueError):
        summaries(first[1:])


def test_donor_result_is_not_assumed_to_be_the_requested_fact() -> None:
    from .boundary import analyze
    from .choose import calibration, layers, with_boundary

    checks, rows = facts("carriers")
    selected = calibration()
    assert layers(selected) == [8, 11, 14] and with_boundary(selected) == [8, 11, 14, 17]
    assert sum(r["calibrated"] for r in checks["settings"]) == 27
    for family in ("blocks", "both"):
        chosen = selected[family]["phrase"]
        assert chosen["calibrated"] and chosen["hits"] == 11
        assert checks["source_checks"][chosen["setting"]] == dict(
            source_on_target=10, switches_with_target_source=10, positive_gap=8, beats_all_on_positive=8)
    summary, _ = analyze(facts("fact_plan")[1] + rows)
    assert summary["same_group"] == 0 and summary["identical_first_id"] == 284
    assert summary["output_checks"]["complete_at_end_logits"]["exact"] == 48
    assert summary["output_checks"]["phrase_logits"]["exact"] == 180


def test_series_keep_hidden_and_displayed_zero_apart() -> None:
    readings = [observed(i, list(range(8)), [0.0]*8, [{3}, {9}]) for i in range(48)]
    row, = series_rows([dict(points=readings)])
    assert row["seen"] == [[True, False]] * 48
    assert row["mass"] == [[0., 0.]] * 48
    assert row["bound_lead"] == [None] * 48
    with pytest.raises(ValueError):
        list(series_rows([dict(points=readings[1:])]))


def test_reciprocity_requires_same_case_controls_and_direction_specific_gains() -> None:
    def side(role: str) -> dict:
        return dict(pair="a", endpoint="listed", setting="both.11.1.phrase."+role, direction=role,
                    run=2, seed=9, group="g", exact=True, random_error=0.0, gap=2.0,
                    **{a+"_route_valid": True for a in ARMS},
                    donor_gain=1.0, donor_share=0.5, self_gain=0.0, unrelated_gain=-1,
                    different_gain=0.5, random_gain=0.2)
    a, b = side("forward"), side("reverse")
    assert reciprocity([a, b])["half_gap"] == 1 and a["paired_half_and_beats_all"]
    assert a["paired_min_share"] == a["paired_margin_over_emergency"] == 0.5
    assert reciprocity([a, dict(b, different_gain=1.0)])["both_directions"] == 0
    assert a["paired_half_and_beats_all"] is False
    assert reciprocity([a, dict(b, random_gain=1.1)])["half_gap"] == 0
    assert a["paired_margin_over_all"] < 0 < a["paired_margin_over_emergency"]
    for change in (dict(exact=False), dict(seed=8), dict(random_error=0.02), dict(gap=0), dict(self_route_valid=False)):
        assert reciprocity([a, dict(b, **change)])["measurable"] == 0
        assert a["paired_half_and_beats_all"] is None
    with pytest.raises(ValueError):
        reciprocity([a])
