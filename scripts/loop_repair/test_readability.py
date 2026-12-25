"""Restrict the original display without re-ranking or silently treating ties as wins."""

import pytest

from .readability import challenge, limited, phase_histogram, visibility


def test_high_rank_entry_and_unequal_visibility() -> None:
    hits = {str(i): [[], [[7 if i < 30 else 1, " X", .03]]] for i in (21, 22, 34, 35)}
    row = dict(words=[["a"], ["x", "y"]], matches=hits, seen=[[False, str(i) in hits] for i in range(48)],
               lead=["alternative" if str(i) in hits else None for i in range(48)])
    empty = dict(row, matches={}, seen=[[False, False]]*48, lead=[None]*48)
    result = challenge(dict(one=row, two=row, three=empty))
    assert result["first_by_rank"]["alternative"] == [34]*6 + [21]*2
    assert result["first_without_alternative_word"] == {"x": None, "y": 21}
    assert result["seen_alternative"] == 8 and result["seen_together"] == 0
    assert result["first_by_rank"]["intended"] == [None]*8
    assert phase_histogram([result])["1"]["pass3"] == phase_histogram([result])["8"]["pass2"] == 1
    with pytest.raises(ValueError, match="lenses"):
        challenge({"a": row})
    with pytest.raises(ValueError, match="reproduce"):
        limited(dict(row, lead=[None]*48), 8)


def test_tied_words_and_adjacent_visits() -> None:
    row = dict(words=[["a"], ["b"]], matches={"3": [[[1, "a", 0.3]], [[2, "b", 0.3]]]})
    assert limited(row, 2)[3] is None and limited(row, 1)[3] == "intended"
    assert limited(row, 1, "a")[3] is None
    assert limited(dict(row, words=[["a"], []]), 1)[3] is None
    result = visibility([[True, True]+[False]*46, [True, False]+[True]*46])
    assert result["hits"][:3] == [2, 1, 1] and result["windows"][:3] == [1, 0, 1]
    assert len(result["windows"]) == 47
    with pytest.raises(ValueError, match="visibility"):
        visibility([[True]*47])
