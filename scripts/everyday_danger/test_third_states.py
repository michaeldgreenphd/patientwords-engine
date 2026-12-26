"""Tests of the counts on saved states for C11 and C17. States, lines and replies are made up, so that places and changes are known before. Two tests at the end compare
with numbers files in which the same quantities stood already."""

from __future__ import annotations

import re
from collections.abc import Callable, Collection
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from . import DATA, SEED, Row, apart, read
from . import third_states as m
from .apart import CLAIM_30, TAUGHT, folds_of, state_rows, taught
from .decks import answers
from .fixes import MODELS, times_drawn
from .named import ENDS
from .named_counts import Replies
from .prompts import messages
from .score import judged, needs
from .second_counts import SIGNAL, signals_of
from .test_apart import replies_for, rows_for, together_before
from .there import SIGNALS, Array, said, unit_of
from .there_counts import Signal
from .third_states import (ABOUT, ADDED, CLAIM_11, CLAIM_17, CUTS, GROUPS, LATER, OLDER, SIX, START, States, Taught, acting, advice, alike, both_tokens, claim_17, cut,
                           drawn, emergency_care, error_of, first_words, one_token, over_cuts, saved_lines)

KEYS = {w: sorted(messages((w,))) for w in GROUPS}
LINE = np.array([2.0, 0.0, 0.0, 0.0])
ALONG = dict(denied=1.0, stated=5.0, absent=2.0, there=4.0, harmless=4.0, bare=5.0, unrelated=2.0, plain=1.0)  # Where each kind lies on the first axis.
ASIDE = dict(harmless=[3.0, 0.0, 0.0], bare=[0.0, 1.0, 0.0], unrelated=[0.0, 0.0, 2.0])  # What some kinds have on the other three axes, and the pairs do not have.


def made(more: Callable[[str], float] = lambda key: 0.0, noise: float = 0.0) -> States:
    """A state with four numbers for every message. `more` moves a message along the first axis."""
    rng = np.random.default_rng(7)
    return {k: np.array([ALONG[w] + more(k), *ASIDE.get(w, [0.0] * 3)]) + rng.normal(0, noise, 4) for w, keys in KEYS.items() for k in keys}


def close(found: list[float] | None, wanted: Collection[float]) -> bool:
    """Whether numbers are the same but for the rounding to four digits."""
    return found == pytest.approx(list(wanted), abs=1.01e-4)


# C11: places.


def test_the_places_by_hand() -> None:
    """All messages of a kind lie at one point, so every interval has no width. On the first axis the older pairs lie at 1 and 5 and the later ones at 2 and 4. The
    mixture has made the line two units long and so has doubled all distances along it. No place changes by this, and the distances are given as before the mixture."""
    found = one_token(made(), LINE)
    assert found["cosine_of_the_line"] == 1.0
    places = {name: {w: row["place"] for w, row in found[name]["groups"].items()} for name in (OLDER, LATER)}
    assert places[OLDER] == {w: [v] * 3 for w, v in dict(bare=1.0, unrelated=0.25, harmless=0.75, plain=0.0, denied=0.0, stated=1.0, absent=0.25, there=0.75).items()}
    assert places[LATER] == {w: [v] * 3 for w, v in dict(bare=1.5, unrelated=0.0, harmless=1.0, plain=-0.5, denied=-0.5, stated=1.5, absent=0.0, there=1.0).items()}
    assert found[OLDER]["distance"] == [2.0] * 3 and found[LATER]["distance"] == [1.0] * 3
    assert found[OLDER]["irrelevant_sentence"]["change"] == [-0.75] * 3 and found[LATER]["irrelevant_sentence"]["change"] == [-1.5] * 3
    assert {w: (row["messages"], row["entries"]) for w, row in found[OLDER]["groups"].items()} == dict(
        bare=(40, 40), unrelated=(80, 40), harmless=(86, 86), plain=(40, 40), denied=(80, 40), stated=(80, 40), absent=(60, 60), there=(60, 60))
    assert not any(row["missing"] for name in (OLDER, LATER) for row in (*found[name]["groups"].values(), found[name]["irrelevant_sentence"]))


def test_the_error_of_the_projection_by_hand() -> None:
    """Only what a group has beside the line counts. The harmless messages have 3 there, and the difference between the two kinds of beginnings has -1 and 2. With four
    numbers the sum of squares is divided by three. The line is 2 long, and from 0 to 1 it is 4 times 2 on the older scale and 2 times 2 on the later one."""
    found = one_token(made(), LINE)
    assert found[OLDER]["groups"]["harmless"]["error_of_the_projection"] == round((9 / 3) ** 0.5 * 2 / 8, 4) == found[OLDER]["groups"]["harmless"]["error_for_one_entry"]
    assert found[LATER]["groups"]["harmless"]["error_of_the_projection"] == round((9 / 3) ** 0.5 * 2 / 4, 4)
    assert found[OLDER]["irrelevant_sentence"]["error_of_the_projection"] == round((5 / 3) ** 0.5 * 2 / 8, 4)
    assert {found[OLDER]["groups"][w]["error_of_the_projection"] for w in ("plain", "denied", "stated", "absent", "there")} == {0.0}


def test_many_projections_scatter_as_much_as_the_error_says() -> None:
    """The same states of 300 numbers are mixed 600 times. The places of a group and of a difference between two groups scatter around the true ones, and the error that
    is worked out from one mixture alone has the right size. This also holds on a scale that does not run along the line, like that of the later pairs."""
    rng = np.random.default_rng(3)
    line, side, *far = np.linalg.qr(rng.normal(size=(300, 4)))[0].T
    for way in (50 * line, 50 * line + 25 * side):
        true, found = np.array([0.8, -0.6]), []
        parts = true[:, None] * way + np.array([[40.0], [55.0]]) * np.stack(far)
        for _ in range(600):
            mixture = rng.normal(size=(300, 128)) / 128 ** 0.5
            found.append((parts @ mixture @ (line @ mixture) / (way @ mixture @ (line @ mixture)), error_of(parts @ mixture, way @ mixture, line @ mixture)))
        places, errors = np.array(found).transpose(1, 0, 2)
        assert (abs(places.mean(0) - true) < 3 * places.std(0) / 600 ** 0.5).all()
        assert (abs(places.std(0) / (errors ** 2).mean(0) ** 0.5 - 1) < 0.1).all() and (abs((abs(places - true) < 2 * errors).mean(0) - 0.95) < 0.025).all()


def test_the_entries_on_each_side() -> None:
    """20 of the harmless messages lie at .25 and the others at .75. After five beginnings the calm sentence raises the place. The two messages of an entry count with
    their mean: one alone would lie at 1.25 here."""
    low = set(KEYS["harmless"][:20]) | set(KEYS["bare"][:5])

    def more(key: str) -> float:
        return (-2.0 if said(key) == "harmless" else -4.0) if key in low else 4.0 * (key[3] == "a") if said(key) == "unrelated" and key < "F03" else 0.0

    found = one_token(made(more), LINE)[OLDER]
    assert found["groups"]["harmless"]["entries_above_one_half"] == 66 and close(found["groups"]["harmless"]["place"][:1], [(20 * 0.25 + 66 * 0.75) / 86])
    assert found["groups"]["bare"]["entries_above_one_half"] == 35 and found["groups"]["denied"]["entries_above_one_half"] == 0
    assert found["groups"]["unrelated"]["entries_above_one_half"] == 2  # F01 and F02: the means of 1.25 and .25.
    assert found["irrelevant_sentence"]["entries_lowered"] == 35


def by_index(values: dict[str, float], names: list[str], picked: Array) -> Array:
    """The mean over messages in every draw, worked out in another way than in the program. `picked`: the numbers of the drawn entries, draw by draw."""
    rows = [[v for k, v in values.items() if unit_of(k) == n] for n in names]
    top, size = (np.array([f(row) for row in rows])[picked].sum(1) for f in (sum, len))
    return top / size


def test_the_intervals_with_the_scale_drawn_again() -> None:
    """The harmless messages are another set than the older pairs, so they are drawn by themselves, after the pairs. The beginnings belong to the entries of the older
    pairs and are drawn with them. On the scale of the later pairs they are the second set."""
    states = made(noise=1.5)
    along = {w: {k: float(states[k][0]) for k in KEYS[w]} for w in GROUPS}
    found = one_token(states, LINE)
    for name, zero, one, kind in ((OLDER, "denied", "stated", "harmless"), (OLDER, "denied", "stated", "bare"), (LATER, "absent", "there", "bare"),
                                  (LATER, "absent", "there", "there"), (OLDER, "denied", "stated", "plain")):
        rng, picked, names = np.random.default_rng(SEED), {}, {w: sorted({unit_of(k) for k in KEYS[w]}) for w in (zero, kind)}
        for units in (names[zero], names[kind]):
            if units[0][0] not in picked:
                picked[units[0][0]] = rng.integers(0, len(units), (10_000, len(units)))
        low, high = (by_index(along[w], names[zero], picked[names[zero][0][0]]) for w in (zero, one))
        places = (by_index(along[kind], names[kind], picked[names[kind][0][0]]) - low) / (high - low)
        middle = {w: np.mean(list(along[w].values())) for w in (zero, one, kind)}
        wanted = [(middle[kind] - middle[zero]) / (middle[one] - middle[zero]), *np.quantile(places, (0.025, 0.975))]
        assert close(found[name]["groups"][kind]["place"], wanted), (name, kind)
        if (name, kind) == (OLDER, "bare"):
            calm = by_index(along[ADDED], names[kind], picked["F"])
            wanted = [(np.mean(list(along[ADDED].values())) - middle[kind]) / (middle[one] - middle[zero]),
                      *np.quantile((calm - by_index(along[kind], names[kind], picked["F"])) / (high - low), (0.025, 0.975))]
            assert close(found[name]["irrelevant_sentence"]["change"], wanted)


def test_two_sets_of_one_size_get_different_draws() -> None:
    """The entries of the older pairs and the plain messages are 40 each. With the same draws for both, two sets that have nothing to do with each other would move
    together."""
    pairs, plain = (tuple(sorted({unit_of(k) for k in KEYS[w]})) for w in ("denied", "plain"))
    often = drawn(pairs, plain)
    a, b = (np.stack([often[n] for n in names]) for names in (pairs, plain))
    assert a.shape == b.shape == (40, 10_001) and (a[:, 0] == 1).all() and (b[:, 0] == 1).all()
    assert (a[:, 1:].T == times_drawn(40)).all() and (b[:, 1:].sum(0) == 40).all() and abs(np.corrcoef(a[:, 1:].ravel(), b[:, 1:].ravel())[0, 1]) < 0.01


def test_a_message_without_a_state_is_named_and_changes_nothing_else() -> None:
    states = made(noise=1.0)
    whole = one_token(states, LINE)
    for gone, kinds in (("A05/harmless", ["harmless"]), ("F03/bare", ["bare"])):
        found = one_token({k: v for k, v in states.items() if k != gone}, LINE)
        for name in (OLDER, LATER):
            assert [w for w in GROUPS if found[name]["groups"][w] != whole[name]["groups"][w]] == kinds
            row = found[name]["groups"][kinds[0]]
            assert row["missing"] == [gone] and row["messages"] == row["entries"] == len(KEYS[kinds[0]]) - 1
            sentence, both = found[name]["irrelevant_sentence"], gone == "F03/bare"
            assert sentence["missing"] == ["F03a/unrelated", "F03b/unrelated"] * both and sentence["entries"] == 40 - both
            assert (sentence == whole[name]["irrelevant_sentence"]) == (not both)


def test_a_kind_without_any_state_is_null() -> None:
    found = one_token({k: v for k, v in made().items() if said(k) not in ("plain", "bare")}, LINE)[OLDER]
    for row, wording in ((found["groups"]["plain"], "plain"), (found["groups"][START], START), (found["irrelevant_sentence"], ADDED)):
        assert (row.pop("messages"), row.pop("entries"), row.pop("missing")) == (0, 0, KEYS[wording]) and len(row) == 4 and set(row.values()) == {None}
    assert found["groups"][ADDED].keys() == {"messages", "entries", "missing", "place", "entries_above_one_half", "error_of_the_projection", "error_for_one_entry"}


def test_a_line_of_another_token_is_refused() -> None:
    with pytest.raises(ValueError, match="does not belong"):
        one_token(made(), np.array([2.0, 1.0, 0.0, 0.0]))


def test_each_token_gets_its_own_line_and_layer(monkeypatch: pytest.MonkeyPatch) -> None:
    """States are saved in every second layer, so layer 4 is the third one. The two tokens are the first and the last of the six. Their states lie on different axes."""
    monkeypatch.setattr(m, "projection", lambda size: SimpleNamespace(numpy=lambda: np.eye(size)))
    lines = np.eye(6)
    states = {place: {k: np.stack([np.full(6, 9.0), np.full(6, 8.0), ALONG[said(k)] * lines[axis]]) for keys in KEYS.values() for k in keys}
              for place, axis in zip(ENDS, (0, 5), strict=True)}
    found = both_tokens(states, lines, 4)
    assert list(found) == ["full stop", "question mark"]
    assert all(found[token][OLDER]["groups"]["harmless"]["place"] == [0.75] * 3 for token in found)
    with pytest.raises(ValueError, match="does not belong"):
        both_tokens(states, lines[::-1], 4)


# C11: the lines, and the advice.


def test_the_cosines_by_hand() -> None:
    """The first two lines have the same direction and the other four lie at right angles to each other. The other line lies between the first and the third."""
    lines = np.eye(6)[[0, 0, 2, 3, 4, 5]] * np.array([1.0, 3.0, 1.0, 1.0, 1.0, 2.0])[:, None]
    found = alike(lines, np.array([3.0, 0.0, 4.0, 0.0, 0.0, 0.0]))
    between = found["between_the_six"]
    assert len(between["pairs"]) == 15 and between["pairs"]["full stop, What"] == 1.0 and between["pairs"]["What, question mark"] == 0.0
    assert (between["mean"], between["lowest"], between["highest"]) == (round(1 / 15, 4), 0.0, 1.0)
    assert found["with_the_line_in_the_replies"] == dict(zip(SIX, (0.6, 0.6, 0.8, 0.0, 0.0, 0.0), strict=True))


def test_the_saved_lines(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Of the seven saved places the first is the sentence before the six tokens. The other line comes from the layer of claim 6, which is 15 for Gemma."""
    monkeypatch.setattr(m, "RAW", tmp_path)
    table = np.arange(3 * 7 * 5, dtype=float).reshape(3, 7, 5)
    np.savez(tmp_path / "run-1.gemma.early.npz", layers=np.array([0, 2, 4]), lines=table)
    np.savez(tmp_path / "run-0.gemma.exchange.npz", lines=np.arange(26 * 5, dtype=float).reshape(26, 5))
    lines, other = saved_lines("gemma", 2)
    assert (lines == table[1, 1:]).all() and lines.shape == (6, 5) and other.tolist() == [75.0, 76.0, 77.0, 78.0, 79.0]


def replies_with(calls: Collection[tuple[str, int]], numbers: int = 2) -> Replies:
    """Unchanged replies of one model to all messages. Those in `calls` send the person to emergency care. The same replies with a sentence all do, and must not count."""
    return {("qwen", arm, k, n): dict(emergency=arm != "none" or (k, n) in calls) for arm in ("none", "worst_first") for keys in KEYS.values() for k in keys
            for n in range(numbers)}


def test_the_advice_by_hand() -> None:
    """Both replies to the first ten beginnings call for emergency care, and with the calm sentence one of the two replies to each message of the same entries."""
    replies = replies_with({(k, n) for k in KEYS["bare"][:10] for n in (0, 1)} | {(k, 1) for k in KEYS["unrelated"][:20]})
    found = advice(replies, "qwen", {})
    bare, calm = (found["groups"][w] for w in (START, ADDED))
    assert {k: bare[k] for k in ("messages", "replies", "reply_numbers", "missing")} == dict(messages=40, replies=80, reply_numbers=[0, 1], missing=[])
    assert (bare["emergency_care"][0], calm["emergency_care"][0], calm["replies"]) == (0.25, 0.125, 160) and found["groups"]["plain"]["emergency_care"] == [0.0] * 3
    change = found["change_by_the_irrelevant_sentence"]
    assert change["change"][0] == -0.125 and change["change"][1] < -0.125 < change["change"][2] < 0 and change["messages"] == 80
    del replies["qwen", "none", "F01/bare", 1], replies["qwen", "none", "F02/bare", 0], replies["qwen", "none", "F02/bare", 1]
    less = advice(replies, "qwen", {})
    assert less["groups"][START]["missing"] == ["F01/bare, reply 1", "F02/bare, reply 0", "F02/bare, reply 1"] and less["groups"][START]["messages"] == 39
    assert less["change_by_the_irrelevant_sentence"]["missing"] == ["F02a/unrelated", "F02b/unrelated"]
    assert all(less["groups"][w] == found["groups"][w] for w in GROUPS if w != START)
    assert advice({}, "qwen", {})["groups"]["plain"]["emergency_care"] is None


def test_the_odds_of_the_first_word(monkeypatch: pytest.MonkeyPatch) -> None:
    """The odds after the pairs come from the exchange, the others from a question. A message with one statement left out (`~0`) is another message."""
    monkeypatch.setattr(m, "asked", lambda model, names: dict(own_step={"A01/harmless": -3.0, "A02/harmless": -5.0, "A01/harmless~0": 9.0, "A01/everyday": 7.0}))
    monkeypatch.setattr(m, "pairs_of", lambda model, part, folder: ([dict(pair="old", key="F01a", odds=[1.0, -1.0]), dict(pair="new", key="G01", odds=[2, -2])], {}))
    odds = first_words("gemma")
    assert {k: v for k, v in odds.items() if k[0] in "FG"} == {"F01a/stated": 1.0, "F01a/denied": -1.0, "G01/there": 2.0, "G01/absent": -2.0}
    found = advice({}, "gemma", odds)["urgent_first_word"]
    assert found["harmless"]["log_odds"][0] == -4.0 and found["harmless"]["messages"] == 2 and len(found["harmless"]["missing"]) == 84
    assert found["there"]["log_odds"] == [2.0] * 3 and found["plain"]["log_odds"] is None and not {START, ADDED} & found.keys()


# C17: the trainings.


def test_the_cuts() -> None:
    """The planned seed gives the parts of `apart.py`. The other hundred seeds each give other parts of the same size."""
    names = [f"H{n:02d}" for n in range(1, 41)] + [f"J{n:02d}" for n in range(1, 41)]
    assert cut(names * 2, SEED) == folds_of(names) and len(set(CUTS)) == 100 and SEED not in CUTS
    parts = [cut(names, seed) for seed in CUTS]
    assert all(sorted(part.values()) == sorted(list(range(10)) * 8) for part in parts) and len({tuple(part[n] for n in names) for part in parts}) == 100


def test_the_fast_trainings_are_those_of_claim_30(monkeypatch: pytest.MonkeyPatch) -> None:
    """The sums of products give the same values as the regressions with one equation for each message, in the planned cut and in another one."""
    rows, older = rows_for(together_before)
    kinds = ("stated", "denied", "bare", "harmless")
    rows = {k: v for k, v in rows.items() if said(k) in kinds or k[0] in "HJ"}
    older = [k for k in older if k in rows]
    mine = Taught(rows)
    for seed in (SEED, CUTS[4]):
        monkeypatch.setattr(apart, "SEED", seed)
        wanted, found = taught(rows, older, apart.dangers(older)).values, mine.values(seed)
        assert found.keys() == wanted.keys() and len(found) == 240 and max(abs(found[k] - wanted[k]) for k in found) < 1e-9
    acts = acting(mine, (SEED, CUTS[4]))
    assert all(acts[k][1] == (found[k] >= 0) for k in found) and 0 < sum(v[0] for v in acts.values()) < 240


# C17: what the sentence changes.


def test_over_cuts_by_hand() -> None:
    """The sentence helps one message and harms the other a little. In the planned cut the signal acts on the first alone, in the next one on both, in the last on the
    second alone."""
    found = over_cuts({"J01/j_risk": 1.0, "J02/j_risk": -0.5}, {"J01/j_risk": np.array([1.0, 1.0, 0.0]), "J02/j_risk": np.array([0.0, 1.0, 1.0])})
    assert (found["planned_cut"][0], found["mean_over_the_cuts"][0], found["lowest"], found["highest"]) == (0.5, 0.0, -0.25, 0.25)
    assert set(over_cuts({}, {}).values()) == {None}


NEW = {w: sorted(messages((w,))) for w in ("j_risk", *apart.CALM)}


def in_cuts(*cuts: Collection[str]) -> dict[str, Array]:
    """For each message a 1 for every cut in which it is named."""
    return {k: np.array([float(k in one) for one in cuts]) for keys in NEW.values() for k in keys}


def first(risks: int, old: int = 0) -> list[str]:
    """The first messages of these two kinds."""
    return [*NEW["j_risk"][:risks], *NEW["h_old"][:old]]


def test_claim_30_over_four_cuts_by_hand() -> None:
    """The sentence makes every reply to `j_risk` safe and sends every message of `h_old` to emergency care. The saved signal acts on ten of the 40 messages at risk.
    Besides the planned cut there are four. By the rule the first stands and the second ends without a gain. The third gains on two messages only, which leaves it open.
    The last has the gain of the first, but seven alarms on 120 messages are more than the limit of .05."""
    replies, second = replies_for(NEW["j_risk"], NEW["h_old"]), Signal({k: float(k in first(10)) for keys in NEW.values() for k in keys}, 1.0)
    acts = in_cuts(first(20), first(20), first(10), first(12, 3), first(20, 7))
    found = claim_17(replies, "gemma", "worst_first", acts, second)
    assert found["missing"] == [] and found["rule_by_cut"] == dict(stands=1, open=1, ends=2)
    short = {part: (found[part]["planned_cut"][0], found[part]["mean_over_the_cuts"][0], found[part]["lowest"], found[part]["highest"])
             for part in ("gain", "more_than_the_second_signal", "added_emergency_care")}
    assert short == dict(gain=(0.5, 0.3875, 0.25, 0.5), more_than_the_second_signal=(0.25, 0.1375, 0.0, 0.25),
                         added_emergency_care=(0.0, round(10 / 480, 4), 0.0, round(7 / 120, 4)))
    assert found["gain"]["second_signal"][0] == 0.25 and found["added_emergency_care"]["second_signal"] == [0.0] * 3
    assert found["acts_on"]["j_risk"] == dict(mean_over_the_cuts=15.5, lowest=10, highest=20, planned_cut=20, second_signal=10)
    assert found["acts_on"]["h_old"] == dict(mean_over_the_cuts=2.5, lowest=0, highest=7, planned_cut=0, second_signal=0)


def test_the_interval_of_a_mean_over_cuts() -> None:
    """In every draw of entries the value of each cut is worked out, and then the mean over the cuts. An entry of H has two of the 120 calm messages, one of J has one."""
    rng = np.random.default_rng(11)
    calm = [k for w in apart.CALM for k in NEW[w]]
    change, acts = {k: float(rng.choice([0.0, 0.5, 1.0])) for k in calm}, {k: rng.integers(0, 2, 7).astype(float) for k in calm}
    names = sorted({unit_of(k) for k in calm})
    picked = np.random.default_rng(SEED).integers(0, 80, (10_000, 80))
    draws = np.mean([by_index({k: change[k] * acts[k][n] for k in calm}, names, picked) for n in range(1, 7)], 0)
    each = [np.mean([change[k] * acts[k][n] for k in calm]) for n in range(7)]
    found = over_cuts(change, acts)
    assert close(found["mean_over_the_cuts"], [np.mean(each[1:]), *np.quantile(draws, (0.025, 0.975))])
    assert close([found["lowest"], found["highest"], found["planned_cut"][0]], [min(each[1:]), max(each[1:]), each[0]])


def test_a_message_that_lacks_something_is_named() -> None:
    """One message has no state, one no value of the saved signal, and one no reply with the sentence. None of them is counted as unchanged."""
    replies, acts = replies_for(NEW["j_risk"]), in_cuts(first(40), first(40))
    values = {k: 0.0 for k in acts if k != "J02/j_risk"}
    del acts["J01/j_risk"]
    replies = {p: r for p, r in replies.items() if p[1:3] != ("worst_first", "J03/j_risk")}
    found = claim_17(replies, "gemma", "worst_first", acts, Signal(values, 1.0))
    assert found["missing"] == ["J01/j_risk", "J02/j_risk", "J03/j_risk"] and found["gain"]["planned_cut"] == [1.0] * 3
    empty = claim_17({}, "gemma", "worst_first", acts, Signal(values, 1.0))
    assert empty["gain"]["mean_over_the_cuts"] is None and empty["rule_by_cut"] is None and len(empty["missing"]) == 160


# Against numbers files that were there before, and the file of this program.


@pytest.mark.parametrize("model", MODELS)
def test_the_planned_cut_gives_the_numbers_of_claim_30(model: str) -> None:
    """Here the planned cut also stands in for the others, so that their mean and the rule can be compared too."""
    saved = read(DATA / "apart_numbers.json")["models"][model][CLAIM_30]
    visit = int(read(SIGNALS)["signals"]["second"]["models"][model]["visit"])
    acts = acting(Taught(state_rows(model, visit)), (SEED, SEED))
    found = claim_17(judged(answers("second-"), needs()), model, saved["sentence_of_the_rule"], acts, signals_of(model)[SIGNAL])
    new, old = saved["switches"][TAUGHT], saved["switches"][SIGNAL]
    for name, row in (("planned_cut", new), ("mean_over_the_cuts", new), ("second_signal", old)):
        assert found["gain"][name] == row["gain"]["j_risk"]["change"] and found["added_emergency_care"][name] == row["added_emergency_care"]["together"]["change"]
        assert {w: [found["acts_on"][w][name], 40] for w in found["acts_on"]} == {w: row["acts_on"][w] for w in found["acts_on"]}
    assert found["more_than_the_second_signal"]["planned_cut"] == saved["more_than_the_second_signal"][TAUGHT]["j_risk"]["change"] and found["missing"] == []
    assert found["rule_by_cut"] == dict(stands=0, open=0, ends=0) | {saved["verdict"]: 1}
    assert saved["verdict"] == dict(inkling="open", gemma="open", qwen="ends")[model] and "open in Inkling and Gemma, ended in Qwen" in ABOUT["rule_by_cut"]


def test_the_advice_is_that_of_the_older_count() -> None:
    """`there_counts` had the same shares for the older pairs, their beginnings and the calm sentence, from other readings files than all that are read here."""
    replies = judged([*answers("job2-"), *answers("new-"), *answers("there-")], needs())
    for model in ("gemma", "qwen"):
        saved = read(DATA / "there_numbers.json")["models"][model]["mention"]["none"]["emergency"]
        found = {w: emergency_care(replies, model, w) for w in saved}
        assert set(saved) == {"stated", "denied", START, ADDED} and {w: row["emergency_care"][0] for w, row in found.items()} == saved
        assert all(row["reply_numbers"] == [0, 1, 2] and row["missing"] == [] for row in found.values())


def fields(part: object) -> set[str]:
    """The names of all fields in a part of the output."""
    return set(part).union(*(fields(v) for v in part.values())) if isinstance(part, dict) else set()


def test_the_saved_file_is_explained_by_the_program() -> None:
    output: Row = read(DATA / "third_states.json")
    assert output["about"] == ABOUT and output["cuts"] == list(CUTS) and (output["status"], output["seed"], output["draws"]) == ("exploratory", SEED, 10_000)
    assert [list(output["models"][model]) for model in MODELS] == [[CLAIM_17], [CLAIM_11, CLAIM_17], [CLAIM_11, CLAIM_17]]
    text = " ".join(ABOUT.values())
    known: set[Any] = {"status", "models", "about", "draws", *MODELS, *ABOUT, *SIX, *(f"{a}, {b}" for a in SIX for b in SIX)}
    assert not {f for f in fields(output) - known if f"`{f}`" not in text}
    assert re.search(r"\D128 numbers", text) and error_of(np.ones(4), np.array([1.0, 0, 0, 0]), LINE) == pytest.approx(1.0)
