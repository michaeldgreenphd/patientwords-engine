"""The written exploratory design balances all draws, directions, conditions and donors."""

from collections import Counter

import pytest

from .bank import unpack
from .clinical import anchors, scenario
from .written import CAPS, SIZES, build, compose, reverse, tasks


def sample(selected: list[str]) -> dict:
    bank = unpack()
    candidates = {k: scenario(bank, k) for k in anchors(bank)}
    return compose(candidates, list(candidates), selected)


def test_no_overlap_and_no_duplicated_questions() -> None:
    choices = ["bank.6.3.phrase.forward", "both.11.123.phrase.forward"]
    plan = sample(choices)
    assert len(plan["affected"]) == 3 and len(set(plan["affected"].values())) == 2
    assert len(plan["tests"]) == 2 + 24
    assert build(plan) == plan["requests"]
    n: Counter = Counter()
    for row in plan["requests"].values():
        if row["mode"] == "copy":
            edits = tasks(plan, row, row["keys"])
            assert len({s.startswith("bank.") for key, s in edits}) == 1
            assert len(edits)*5 + 4*len(row["keys"]) <= SIZES["copy"]
            for key, s in edits:
                n[key, s, row["draw"]] += 1
        else:
            assert len(row["items"]) <= SIZES[row["mode"]]
            for item in row["items"]:
                for k, name in item["links"]:
                    assert (row["mode"] == "think") == (name == "think")
                    n[k, name, row["draw"]] += 1
    expected: Counter = Counter()
    for k, item in plan["tests"].items():
        for draw in range(11 if item["affected"] else 1):
            for s in choices:
                expected[k, s, draw] += 1
                if item["affected"]:
                    expected[k, reverse(s), draw] += 1
            for mode in ("name", "explain", "think"):
                expected[k, mode, draw] += 1
    assert n == expected
    assert CAPS["think"] > CAPS["plain"] == CAPS["copy"]


def test_prohibit_repeated_settings_and_final_token_tricks() -> None:
    x = "active.11.3.phrase.forward"
    with pytest.raises(ValueError):
        sample([x, x])
    with pytest.raises(ValueError):
        sample([x.replace("phrase", "last")])
