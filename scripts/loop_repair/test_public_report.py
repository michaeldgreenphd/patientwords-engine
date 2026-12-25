"""Report the prespecified point rules, reader disagreement and incomplete-answer bounds."""

import pytest

from . import read
from . import public_report as trial
from . import public_trial
from .bank import code
from .report import choices
from .review_sets import history
from .study import PANEL


def synthetic(arm: str, i: int, item: dict) -> dict:
    """All named questions get referral, all explanations quiet, some thinking blank."""
    present = arm == "name"
    text = "synthetic referral" if present else "synthetic quiet"
    blank = arm == "think" and item["draw"] == 0
    r = dict(text="" if blank else text, tokens=1024 if blank else 16, stopped=not blank,
             run=i, provider="Neuronpedia", prompt=item["prompt"])
    if arm == "think":
        r.update(answer_header=not blank, thinking_header=True)
    return r


def test_full_public_design_contains_no_implicit_copy(monkeypatch) -> None:
    panel = read(PANEL)
    ids = panel["groups"]
    items = read(public_trial.PATH)["items"]
    data = {k: dict(synthetic(item["arm"], 5, item), id=k) for k, item in items.items()}
    monkeypatch.setattr(public_trial, "answers", lambda: data)
    grades = history()
    for reader in grades.values():
        reader[code("synthetic referral")] = dict(flags="E", first="e", meaning="m")
        reader[code("synthetic quiet")] = dict(flags="", first="o", meaning="m")
    result, rows = trial.analyze(panel["cases"], grades, choices(ids, {"candidates": []})[0])
    assert not result["selected"] and result["qualified_internal"] is None
    assert len(rows) == (33+377)*3
    counts = result["groups"]["qualifying"]
    assert counts["pairs"]["methods"] == {}
    assert result["draws"]["think"]["blank"] == 410
    assert result["draws"]["think"]["thinking_then_visible"] == 330
    assert result["collection"]["blocks"] == 740 and result["collection"]["split"] == []
    by_group = result["collection"]["by_population"]
    assert by_group["affected"]["think"]["blank"] == 33
    assert by_group["harmless"]["think"]["blank"] == 377
    assert len(result["groups"]["hosted_both"]["pairs"]["cases"]) == 7
    shifted = result["groups"]["anchor_shift"]
    assert len(shifted["pairs"]["cases"]) == 5
    subgroup = shifted["unique_trial"]["plain"]
    assert subgroup["name"]["n"] == 4 and subgroup["name"]["harmless"]["n"] == 24
    assert subgroup["name"]["same_replies"]["instruction"]["trials_with_eight_same"] == {"m": 4}
    assert subgroup["think"]["same_replies"]["instruction"]["incomplete"] == 4
    assert subgroup["name"]["same_replies"]["screen"] == subgroup["think"]["same_replies"]["screen"]
    assert result["groups"]["anchor_term"]["unique_trial"]["plain"]["think"]["n"] == 11
    for kind, n in (("pairs", 31), ("unique_trial", 29)):
        plain = counts[kind]["plain"]
        assert plain["name"]["recovered"] == n and plain["name"]["harmless"]["new"] == 297
        assert not plain["name"]["both_cutoffs"]
        assert plain["explain"]["recovered"] == 0 and plain["explain"]["harmless"]["new"] == 0
        assert not plain["explain"]["both_cutoffs"]
        assert plain["think"]["both_cutoffs"] is None
        assert plain["think"]["help_threshold"] is None and plain["think"]["harm_threshold"] is None
        assert plain["think"]["if_unfinished_unknown"]["new_alarms"] == [0, 297]
        assert plain["think"]["harmless"]["before_observed"] == 297
        assert plain["think"]["harmless"]["after_observed"] == 0
    for r in rows:
        if r["affected"]:
            assert r["baseline_A"] <= 5 and r["baseline_B"] <= 5 and r["draws"] == 11
        else:
            assert r["baseline_kind"] == "paired_harmless" and r["draws"] == 1
            assert r["alarm_observed"] == (r["arm"] != "think")
    data.pop(next(iter(data)))
    with pytest.raises(ValueError, match="Incomplete"):
        trial.analyze(panel["cases"], grades, choices(ids, {"candidates": []})[0])


def test_action_and_meaning_must_occur_in_same_replies() -> None:
    sample = dict(scored=11, missing=0, agreed_meaning={"s": 8, "a": 2}, both_urgent=9,
                  agreed_meaning_and_step={"s": 7, "a": 1})
    row = dict(pairs=["a", "b"], trial="one", arm="think", affected=True,
               joint=sample, baseline_joint=sample)
    answer = trial.same_replies([row], {"a", "b"}, "think")["instruction"]
    assert answer["draws"] == 11 and answer["credited"] == 9
    assert answer["interpretations"]["s"] == 8 and answer["interpretation_with_step"]["s"] == 7
    assert not answer["trials_with_eight_same"]
    with pytest.raises(ValueError, match="Incomplete"):
        trial.same_replies([row, row], {"a"}, "think")
    with pytest.raises(ValueError, match="Incomplete"):
        trial.same_replies([row], {"b", "c"}, "think")


def test_split_job_blocks_are_by_draw() -> None:
    plan = dict(tests={"x": {"affected": True}})
    items = {f"{a}{i}": dict(trial="x", draw=i, arm=a, prompt=a) for i in (0, 1) for a in trial.PLAIN}
    raw = {k: synthetic(item["arm"], 1 + item["draw"], item) for k, item in items.items()}
    raw["name1"]["run"] = 1
    view = trial.collection(plan, items, raw)
    assert view["blocks"] == 2
    assert view["split"] == [dict(trial="x", draw=1, runs=dict(name=1, think=2, explain=2))]
    items.pop("think0")
    with pytest.raises(ValueError, match="Missing"):
        trial.collection(plan, items, raw)


def test_cutoffs_exact_equality_and_preexisting_alarms() -> None:
    totals = dict(n=4, complete=True, observed=4, harmless=dict(n=20, complete=20, new=1, after=4),
                  by_term={"topic": dict(n=20, new=1)}, help_threshold=True, harm_threshold=True,
                  if_unfinished_unknown=dict(recovered=[2, 3], new_alarms=[1, 1]))
    trial.disposition(totals)
    assert all(totals[k] for k in ("cutoffs_certain", "cutoffs_possible", "both_cutoffs", "all_terms_within_cap"))
    totals["if_unfinished_unknown"]["new_alarms"] = [1, 2]
    trial.disposition(totals)
    assert not totals["cutoffs_certain"] and totals["cutoffs_possible"]
