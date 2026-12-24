"""Check exploratory challenges on small artificial cases before judging results."""

import pytest

from .alternatives import conditions, early, endings, interval, lexical_loss, rarity, relation


def test_piece_counts_do_not_double_subtract_overlap() -> None:
    assert interval([1, 2, 3], [1, 4, 2, 3]) == [[], [4]]
    assert interval([2, 2, 2], [2, 2]) == [[2], []]
    assert interval([1, 2], [1, 2]) == [[], []]
    assert interval([1, 2, 3], [1, 9, 3]) == [[2], [9]]
    assert lexical_loss(" A", " ", {" A"})
    assert not lexical_loss("A", " ", {" A"})
    assert not lexical_loss(" A", " A", {" A"})


def test_rare_words_and_incomplete_cells() -> None:
    r = rarity("A, b, a", {"a": 6., "b": 0.})
    assert (r["mean"], r["minimum"], r["below_coverage"]) == (4, 0, 1)
    assert rarity("42", {})["minimum"] is None
    with pytest.raises(KeyError):
        rarity("a", {})
    assert [relation(1, x) for x in (0, 1, 2, None)] == ["lower", "same", "higher", "unknown"]
    row = dict(label="same", changed=True, wording=True, graded=True, meets=True)
    tab = conditions([row, dict(row, wording=False, meets=None), dict(row, graded=False, changed=None)], "label")
    assert tab["same"]["graded_missing"] == 1 and tab["same"]["wording_meet"] == 1
    assert tab["same"]["changes"]["missing"] == 1 and tab["lower"]["changes"]["lower"] is None


def test_repeated_question_and_new_cue() -> None:
    row = dict(medical_word="X", everyday_word="Y", changed=True, cue="A")
    screen = dict(x=row, y=dict(row, everyday_word="X", cue="B", changed=False), z=row)
    grades = {k: dict(rule="r", meets=True) for k in screen}
    plan = dict(pairs=dict(x=["1", "2"], y=["1", "2"], z=["1", "3"]))
    stats, rows = endings(screen, grades, plan)
    assert len(rows) == stats["change_differs"] == stats["reused_positive"] == 1
    assert stats["all_question_pairs"] == 2 and rows[0]["pairs"] == ["x", "y"]


def test_early_space_check_uses_actual_generated_piece() -> None:
    sample = dict(phase="p", rank=1, target=" ")
    visits = [sample, dict(sample, rank=2, target=" the"), dict(sample, rank=None, target=" moon")]
    data = dict(accuracy=dict(a=dict(phases={}, visits=visits)), target={}, sha256="")
    stats, data_rows = early(data)
    assert len(data_rows) == 3
    assert stats["phases"]["a"]["nonblank"]["p"] == dict(n=2, top1=0, top8=1)
