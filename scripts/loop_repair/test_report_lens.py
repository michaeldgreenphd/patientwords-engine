"""The figure, summaries and table must share the exact same top-eight measurements."""

import pytest

from . import DATA, read
from .bank import SIDES
from .report_lens import agreement_window, compute, paired_display, plot, sequence, strongest


def test_strongest_uses_the_smaller_of_the_two_drops() -> None:
    grades = {"b": dict(meets=True, smaller_drop=7), "c": dict(meets=True, smaller_drop=7),
              "a": dict(meets=True, smaller_drop=5)}
    assert strongest(["c", "b", "a"], grades, "x") == "b"
    assert strongest([], {}, "x") == "x"


def test_plot_counts_missing_token_form_separately() -> None:
    record = dict(term="unit", terms=["one", "two"], meanings=[["one"], ["two"]],
                  raw=dict(prompts=["one now", "two now"]))
    vocab = dict(ids=[[1, 2]]*2, phrase=[[-2]]*2,
                 vocabulary=dict(forms={"one": dict(first="one", ids=[1]), "two": dict(first="two", ids=[3, 4])},
                                 exact=[[1], []], widened=[[1], [3]]))
    labs = [["two", "one", *list("abcdef")]] * 48
    probs = [[0.5, 0.2]+[0.01]*6]*48
    hosted = {kind: [labs, probs] for kind in read(DATA / "protocol.json")["lenses"]}
    observations = {"u": dict(tokens=["to", " now"], ids=[1, 2], positions=[0, 1],
                              readings=[hosted, hosted], source="1")}
    links = [dict(key="u", pair="k", task=t, side=s) for s in SIDES for t in ["raw", "questions"]]
    rows = compute({"k": record}, {"k": vocab}, observations, links)
    assert len(rows) == 48
    view = plot(rows, "k", record, True)
    assert view["series"]["JACOBIAN_LENS/exact/medical"]["alternative"] == [None]*48
    assert view["series"]["JACOBIAN_LENS/widened/medical"]["alternative"] == [0.5]*48
    assert view["series"] == view["question_series"]
    assert rows[0]["points"][0]["matches"] == [[[2, "one", 0.2]], []]
    assert view["layer"][17:19] == [17, 6]
    assert rows[0]["unread"] == 48
    assert rows[1]["sustained"] == 0 and rows[1]["end"] == "alternative"
    assert all(r["phrase_position"] == 0 for r in rows)
    assert {r["piece"] for r in rows if r["site"] == "last"} == {" now"}
    assert {r["token_position"] for r in rows if r["site"] == "last"} == {1}
    paired = paired_display(rows)
    assert len(paired) == 8
    assert all(r["opposed"]["first"] is None for r in paired)
    assert all(r["everyday_alternative"]["first"] == 0 for r in paired if r["form"] == "widened")
    assert all(r["everyday_alternative"]["first"] is None for r in paired if r["form"] == "exact")
    with pytest.raises(ValueError, match="Incomplete"):
        paired_display(rows[1:])
    with pytest.raises(ValueError, match="Duplicate"):
        paired_display(rows + rows[:1])


def test_two_successive_majorities_can_disagree_on_the_lenses() -> None:
    votes = {key: [i in indices for i in range(48)] for key, indices in
             (("a", [0, 17, 18]), ("b", [0, 1, 17, 18, 47]), ("c", [1, 47]))}
    result = agreement_window(votes)
    assert result["first"] == 17 and result["phase"] == "pass1"
    assert result["windows"] == [17] and result["agreement"] == ["a", "b"]
    assert result["crossing"] == [17] and not result["within_phase"]
    assert result["end"] == ["b", "c"]
    assert result["first_by_lens"] == dict(a=17, b=0, c=None)
    with pytest.raises(ValueError):
        agreement_window(dict(votes, c=[True]))


def test_opposite_readings_must_come_from_the_same_instrument() -> None:
    rows = []
    for j, lens in enumerate(read(DATA / "protocol.json")["lenses"]):
        for side in SIDES:
            value = ("intended" if j < 2 else None) if side == "medical" else ("alternative" if j else None)
            points = [dict(visit=i, lead=value, bound_lead=None, seen=[True, True]) for i in range(48)]
            rows.append(dict(pair="p", task="raw", site="phrase", form="exact", lens=lens, side=side, points=points))
    cell, = paired_display(rows)
    assert cell["everyday_alternative"]["first"] == 0 and cell["medical_intended"]["first"] == 0
    assert cell["everyday_intended"]["first_seen"] == 0 and cell["everyday_intended"]["first"] is None
    assert cell["opposed"]["first"] is None
    for r in rows:
        if r["side"] == "medical":
            r["points"][23]["lead"] = r["points"][24]["lead"] = "intended"
    cell, = paired_display(rows)
    assert cell["opposed"]["first"] == 23 and cell["opposed_bounded"]["first"] is None
    assert cell["opposed"]["within_phase"] == ["pass2"] and not cell["opposed"]["crossing"]


def test_intervals_keep_gaps_distinct_from_a_switch() -> None:
    seq = sequence([0, 1, 12, 46], [14, 15, 16])
    assert seq["covered"] == 11
    assert seq["intervals"] == [dict(start=0, end=2, leader="intended"),
                                dict(start=12, end=13, leader="intended"),
                                dict(start=14, end=17, leader="alternative"),
                                dict(start=46, end=47, leader="intended")]
    assert seq["changes"] == [dict(from_visit=13, to_visit=14, winner="alternative", adjacent=True),
                              dict(from_visit=17, to_visit=46, winner="intended", adjacent=False)]
    assert sequence([], []) == dict(intervals=[], changes=[], covered=0)
    with pytest.raises(ValueError, match="majorities"):
        sequence([2], [3])
    with pytest.raises(ValueError, match="window"):
        sequence([47], [])


def test_packet_joins_all_pairs_and_separates_first_and_later_passes() -> None:
    from .report_lens import by_pass
    from .stopped import lexicon
    from .study import PANEL

    rows = []
    for k, windows in (("a", [10, 11, 31, 32]), ("b", [])):
        for task in ("questions", "raw"):
            for site in ("phrase", "last"):
                for form in ("exact", "widened"):
                    a = agreement_window({m: [i in windows for i in range(48)] for m in "abc"})
                    rows.append(dict(pair=k, site=site, task=task, form=form,
                                     medical_intended=a, everyday_intended=a, everyday_alternative=a,
                                     alternative_bounded=a, opposed=a, opposed_bounded=a))
    groups = dict(qualifying=["a", "b"], restricted=["b"], threshold_controls=[], all_threshold=["a", "b"])
    view = by_pass(rows, groups)
    main = view["qualifying"]["questions/phrase/exact"]["opposed"]
    assert main["first"]["pass1"] == main["first"]["unresolved"] == 1
    assert main["first"]["pass3"] == 0 and main["within"]["pass3"] == 1
    with pytest.raises(ValueError):
        by_pass(rows[1:], groups)
    assert set(lexicon()[0]) == set(read(PANEL)["groups"]["examined"])
