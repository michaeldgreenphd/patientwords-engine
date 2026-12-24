"""The exploratory tables preserve missing and nonpositive gaps and matched arms."""

import pytest

from .report_copy import audit, copies, table


def test_all_fact_arms_keep_their_own_baseline() -> None:
    rows = list(copies("fact_plan"))
    meta = audit(rows)
    assert meta["comparisons"] == 12*56 and meta["rows"] == 12*56*5
    assert meta["non_exact_self"] == 0 and meta["without_routes"] == meta["rows"]
    for r in rows:
        if r["arm"] == "self":
            assert r["word"] == r["everyday_word"]
        if (r["gap"] or 0) <= 0:
            assert r["share"] is None
    with pytest.raises(ValueError):
        audit(rows[1:])
    with pytest.raises(ValueError):
        audit(rows + rows[:5])
    summary = table(rows)
    assert len(summary) == len(rows)//4 and all(r["cells"] == 4 for r in summary)
    with pytest.raises(ValueError):
        table(rows + rows[0:1])


def test_never_average_flanks_or_discard_negative_improvement() -> None:
    r = dict(pair="p", direction="forward", arm="donor", endpoint="listed", component="active",
             passes="0", position="phrase", share=-2.0, gain=-4.0, gap=2.0, switch=False, beats_all=False, layer=5)
    end = dict(r, layer=23, share=1.5, switch=True, gain=3.0, beats_all=True)
    result = table([r, end])
    assert [v["median_share"] for v in result] == [-2.0, 1.5]
    assert [v["strict_wins"] for v in result] == [0, 1]
    extra = table([dict(r, endpoint="continuation", switch=None, share=None, gap=0)])[0]
    assert extra["switches"] is None and extra["strict_wins"] is None and not extra["positive_gaps"]


def test_observed_choice_means_entire_distinct_single_token_words() -> None:
    from .effects import ARMS
    from .report_copy import choice_changes
    from .study import alternatives

    screen = dict(changed=True, medical_piece=" A", medical_token=4, medical_word="a",
                  everyday_piece=" B", everyday_token=1, everyday_word="b")
    labels = alternatives(screen)
    assert alternatives(dict(screen, everyday_word="bb")) == []
    assert alternatives(dict(screen, changed=False)) == []
    for direction in ("forward", "reverse"):
        s = "active.8.1.phrase." + direction
        data = [dict(label=["k", "base", i], logits=[[0.0, 1-i]]) for i in range(4)]
        data += [dict(label=["k", s, a], logits=[[0.0, 0.75]]) for a in ARMS]
        rows = choice_changes("k", s, labels, dict(rows=data, watch=[1, 4]))
        assert rows["donor"]["choice_share"] == (0.75 if direction == "forward" else 0.25)
        assert rows["donor"]["choice_gap"] == 1 and not rows["donor"]["choice_beats_all"]
