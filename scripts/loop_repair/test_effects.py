"""Numeric and pairing checks on exploratory readouts and state transfers."""

from math import log

import pytest

from . import read
from .design import RULES
from .effects import channels, comparisons, flatten, log_mass, odds, share


def test_unclipped_and_reversed() -> None:
    assert share(5, 1, -1, True) == {"gap": 4, "gain": 6, "share": 1.5}
    assert share(5, 1, -1, False)["share"] == -0.5
    assert share(1, 5, -2, False)["share"] is None
    assert share(1, 1, 1, False)["share"] is None
    assert share(1, None, 1, True)["gain"] is None
    assert log_mass([-10000.0, -10000.0]) == pytest.approx(-10000 + log(2))


def test_split_is_a_separate_path() -> None:
    spec = read(RULES)["extension"]
    a, b = spec["positive"], spec["negative"]
    table = {a: [1, 2], b: [3], "alt": [4], "other": [4]}
    case = {"care": [a, "alt", "other"], "other": [b]}
    main = channels(case, table, False)
    extra = channels(case, table, True)
    assert main == [[(4,)], [(3,)]]
    assert odds([1, 2, 3, 4], [[-4, -7, -8, -9]], main)["L"] == -1
    assert odds([1, 2, 3, 4], [[-4, -7, -8, -9], [-8, -1, -2, -3]], extra)["L"] == 3
    assert odds([1], [[-1]], [[], [(1,)]])["L"] is None
    with pytest.raises(ValueError):
        channels(dict(care=["alt"], other=["other"]), table, False)


def test_matched_controls_on_every_fact() -> None:
    rows = list(comparisons("fact_plan"))
    assert len(rows) == 12*56
    for r in rows:
        assert r["exact"]
        # Original fact runs retained normalized float32 log probabilities.
        assert abs(r["arms"]["self"]["gain"] or 0) < 1e-6
        assert r["random_error"] < 0.01
        assert flatten(r)["self_max_abs"] == 0


def test_self_uses_raw_difference_even_if_normalization_differs() -> None:
    from .effects import ARMS, measure

    k, s = "f", "active.8.3.last.forward"
    case = dict(care=["a"], other=["b"])

    def fake(label: list, delta: float = 0) -> dict:
        return dict(label=label, logp=[[-2.0+delta, -1]], logits=[[1, 2]], text="a ", first=1, diff=0.0, ids=[1])

    rows = [fake([k, "base", i]) for i in range(4)]
    rows += [fake([k, s, arm], 3.0e-7) for arm in ARMS]
    data = {k: {"pieces": {"a": [1], "b": [2]}}}
    block = dict(rows=rows, watch=[1, 2], norms=dict(max_relative=0.0))
    r = measure(k, s, case, data, block, False)
    assert r["arms"]["self"]["gain"] == 0
    assert r["exact"] and not r["beats_all"]


def test_nearer_and_persistent_are_distinct() -> None:
    from .persistence import check, point

    base = [1, 0, 1]
    exact = [1, 1, 0]
    sideways = [1, 0.75, 1.25]
    a = [base, base]
    data = [a, [exact, base], [exact, exact], a, a, a, a, [sideways, base]]
    r = check("active.11.1.phrase.forward", "donor", data)
    assert r["phrase_lost_proximity"] and not r["phrase_returned_exact"]
    assert r["last_last_closer"] == 17 and r["last_returned_exact"]
    assert r["phrase_unchanged_check"] and r["last_unchanged_check"]
    assert not check("active.11.2.phrase.forward", "donor", data)["phrase_unchanged_check"]
    assert not check("active.11.1.phrase.forward", "self", data)["phrase_unchanged_check"]
    assert point([0, 0, 0])["closer"] is None
    with pytest.raises(ValueError):
        point([1, 3, 1])


def test_physical_and_logical_post_loop_locations() -> None:
    from .persistence import check, visits

    assert visits("active.5.0.phrase.forward") == [5]
    assert visits("bank.6.23.phrase.forward") == [18, 30]
    assert visits("blocks.17.123.last.reverse") == [17, 29, 41]
    last = "active.23.0.last.reverse"
    assert visits(last) == [47]
    base, moved = [1, 0, 1], [1, 1, 0]
    steps = [[base, base]]*7 + [[base, moved]]
    assert check(last, "donor", steps)["last_unchanged_check"]
    steps[6] = [base, moved]
    assert not check(last, "donor", steps)["last_unchanged_check"]
    with pytest.raises(ValueError):
        visits("message.23.3.last.reverse")
