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


def test_archived_locations_and_figure_agree_with_the_dose_data() -> None:
    import json
    from xml.etree import ElementTree

    from scripts.wording_circuits.lessons import read_rows
    from scripts.wording_circuits.weekend import ROOT

    result = json.loads((ROOT / "result_c.json").read_bytes())
    labels = read_rows(ROOT / "labels_c.csv")
    assert len(labels) == 336 and len(result["spans"]) == 28
    assert result["repeated"] == 56 and not result["different"]
    for row in labels:
        if row["layer"] == "15":
            assert row["edited_from"] == row["start"]
        else:
            assert int(row["edited_from"]) > int(row["start"])
        assert int(row["flagged"]) == int(int(row["longest_run"]) > 8 or
                                          int(row["nonletters"]) * 10 > int(row["characters"]) * 3)
    fig = ElementTree.parse(ROOT / "figures" / "dose.svg")
    assert len(fig.findall("{*}circle")) == 20
    assert len(fig.findall("{*}polyline")) == 4
