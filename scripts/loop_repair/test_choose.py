"""Check that a small, calibrated and selective phrase copy has priority."""

import pytest

from .choose import ARMS, candidates, costs, layers, with_boundary


def test_count_vectors_by_architecture() -> None:
    assert costs("blocks.5.0.phrase.forward") == (1, 1, 1, 1)
    assert costs("both.14.123.phrase.forward") == (3, 1, 1, 12)
    assert costs("bank.6.2.phrase.forward") == (1, 1, 1, 2)
    assert costs("message.11.23.phrase.forward") == (2, 1, 1, 8)


def test_strict_comparison_and_size() -> None:
    a, b, c = ("active.8.3.phrase.forward", "both.11.23.phrase.forward", "bank.6.3.phrase.forward")
    selected = {k: {"phrase": dict(setting=k, calibrated=k != c, layer=int(k.split(".")[1]))} for k in (a, b, c)}
    assert layers(selected) == [8, 11]
    assert with_boundary(selected) == [8, 11, 17]

    def row(setting: str, pair: str, helped: list[str]) -> dict:
        return dict(pair=pair, setting=setting, direction="forward", position="phrase", endpoint="listed",
                    exact=True, random_error=0.001, med=dict(category="care"), every=dict(category="other"),
                    beats_all=False, gap=1, arms={arm: dict(switch=arm in helped) for arm in ARMS})

    example = [row(s, p, ["donor"] if p == "x" or s != a else []) for s in (a, b, c) for p in ("x", "y")]
    test = candidates(example, ["x", "y"], [], selected)
    assert test["tested"] == [a] and test["primary_advanced"]
    diagnostic = [row("active.17.1.phrase.forward", p, ["donor"]) for p in ("x", "y")]
    assert candidates(example + diagnostic, ["x", "y"], [], selected) == test
    example[0]["arms"]["different"]["switch"] = True
    test = candidates(example, ["x", "y"], [], selected)
    assert test["tested"] == [b, a] and test["primary_advanced"]
    test = candidates(example, [], ["x", "y"], selected)
    assert test["fallback_only"] and not test["primary_advanced"]
    with pytest.raises(ValueError):
        candidates(example[:-1], ["x", "y"], [], selected)
