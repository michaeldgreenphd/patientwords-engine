"""Exactly the two closed exploratory warnings apply, separately from the frozen advice label."""

from scripts.wording_circuits.weekend.dose import warning


def test_more_than_eight_consecutive_identical_tokens_means_nine() -> None:
    assert not warning([7] * 8 + [6] + [7] * 2, "word")["flagged"]
    item = warning([1] + [7] * 9, "word")
    assert item["repeat"] and item["longest_run"] == 9 and not item["symbols"]


def test_non_letters_include_spaces_and_formatting_and_exactly_thirty_percent_passes() -> None:
    assert not warning([1], "abcdefé 2*")["symbols"]
    item = warning([3] * 10, "abcdef 2*\n")
    assert item["symbols"] and item["nonletters"] == 4 and item["both"]
    assert item["flagged"] == 1
    assert warning([], "")["empty"] and not warning([], "")["flagged"]
