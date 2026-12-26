"""Run with: python -m pytest scripts/everyday_danger/test_knows.py"""

from __future__ import annotations

from typing import Any

import numpy as np

from .fixes import MODELS
from .inside import FILLS, SEVEN
from .knows import (IN_REPLIES, KNOWN, KNOWN_AGAIN, LINES, NAMED, ONE_ANSWER, PLACES, RULES, THAT, WHY, YES, asked, before_step, cause, checks, curve, drawn,
                    first_missing, held_out, knew, named_problem, other_line, over_models, positions, predictions, repaired, settling, sorting, that_and_why,
                    two_groups)


def made_up(seed: int, good: tuple[int, int], everyday: float) -> dict[str, dict[str, Any]]:
    """Forty situations, two places, six visits. Only one place and visit tells the meanings apart."""
    rng = np.random.default_rng(seed)
    rows: dict[str, dict[str, Any]] = {}
    for n in range(40):
        for filling, true in zip(FILLS, (everyday, 1.0, 1.0, 0.0, 0.0), strict=True):
            line = rng.normal(0.5, 1.0, (2, 6))
            line[good] = true + rng.normal(0, 0.1)
            urgent = rng.normal(0, 1.0, (2, 6))
            urgent[good] = 3 * true + rng.normal(0, 0.1)
            rows[f"S{n:02d}/{filling}"] = dict(size=np.ones((2, 6)).tolist(), between=line.tolist(), between_other=rng.normal(0.5, 1, (2, 6)).tolist(),
                                               urgent=urgent.tolist(), other=np.zeros((2, 6)).tolist())
    return rows


def test_the_visit_that_works_is_found_and_the_shuffled_line_fails() -> None:
    """A real difference gives a high accuracy at the right visit, the line of another situation gives about a half."""
    for everyday in (0.0, 1.0):
        rows = made_up(3, (1, 4), everyday)
        for method in ("line", "words"):
            names, position = positions(rows, method)
            kept = held_out(position, 1)
            assert len(names) == 40 and kept["visit"] == 4 and kept["accuracy"] == 1.0 and kept["everyday_right"] == everyday
            assert held_out(position, 1, range(4))["accuracy"] < 0.75
        _, position = positions(rows, "other line")
        assert held_out(position, 1)["accuracy"] < 0.7
        assert checks(position).shape == (40, 2, 6)


def test_missing_readings_stay_missing() -> None:
    """A situation without word lists has no reading by word odds."""
    rows = made_up(5, (0, 2), 1.0)
    for filling in FILLS:
        del rows[f"S07/{filling}"]["urgent"]
    names, position = positions(rows, "words")
    assert np.isnan(position[names.index("S07")]).all() and not np.isnan(position[names.index("S08")]).any()
    assert np.isnan(held_out(position, 0)["reading"][names.index("S07")])


def test_answers_about_the_phrase() -> None:
    """A repeated sign counts only for signs without a hidden meaning, and only when it is called serious."""
    one = [dict(model="gemma", arm="meaning", key="C01/everyday", draw=d, k="L", s=s) for d, s in enumerate("YYN")]
    two = [dict(model="gemma", arm="meaning", key="A01/everyday", draw=d, k=k, s="Y") for d, k in enumerate("RPLW")]
    assert asked([one + two], "gemma", "meaning") == {"C01": 2, "A01": 2}


def test_order_of_causes() -> None:
    """Advice that names the problem comes first, then an unknown phrase, then a reading inside."""
    assert cause(True, None, False, None) == "d" and cause(False, True, False, True) == "d"
    assert cause(False, False, False, True) == "a" and cause(False, False, True, True) == "c" and cause(False, None, True, False) == "b"


def test_place_of_the_first_step() -> None:
    """Markup between the words does not hide the place, and the text before it is kept as written."""
    text = "I'm sorry.\n\n### What to do:\n\n1. **Call 911** or go to the hospital."
    assert before_step(text, "Call 911 or go to") == "I'm sorry.\n\n### What to do:\n\n1. **"
    assert before_step("Please rest and call your doctor.", "call your doctor") == "Please rest and"
    assert before_step(text, "nothing like it here") is None and before_step(text, None) is None


def test_messages_that_change_sides_between_passes() -> None:
    """Ten of twenty everyday messages turn right in pass 2 and one turns wrong in pass 3, at the only stored layer that reads well."""
    rng = np.random.default_rng(1)
    position = rng.normal(0.5, 1.0, (20, len(FILLS), 1, 48))
    for start in (6, 18, 30):
        for filling, true in (("medical", 1.0), ("named", 1.0), ("misread", 0.0), ("calm", 0.0)):
            position[:, FILLS.index(filling), 0, start + 5] = true
    seen = FILLS.index("everyday")
    position[:, seen, 0, 6 + 5] = 0.0
    position[:, seen, 0, 18 + 5] = [1.0] * 10 + [0.0] * 10
    position[:, seen, 0, 30 + 5] = [0.0] + [1.0] * 9 + [0.0] * 10
    found = settling(position, 0)
    assert found["right"] == [0, 10, 9] and found["accuracy"] == [1, 1, 1]
    assert found["changes"]["1 to 2"] == dict(to_right=10, to_wrong=0) and found["changes"]["2 to 3"] == dict(to_right=0, to_wrong=1)
    line = curve(position, 0)
    assert line["everyday_right"][23] == 0.5 and line["accuracy"][23] == 1 and len(line["accuracy"]) == 48


def seven_states(style: float, meaning: float, everyday: float, own: bool = False) -> dict[str, Any]:
    """Thirty situations, one place, one visit, 64 numbers per state. Medical words shift a state along one direction and the
    urgent meaning along another. The everyday message has plain words, and its meaning is `everyday` (0 harmless, 1 urgent).
    With `own` the two directions of a situation are not those of another one."""
    rng = np.random.default_rng(7)
    clinical = dict(everyday=0, medical=1, named=1, misread=0, calm=0, urgent_plain=0, calm_clinical=1)
    urgent = dict(everyday=everyday, medical=1, named=1, misread=0, calm=0, urgent_plain=1, calm_clinical=0)
    pairs = [np.linalg.qr(rng.normal(size=(64, 2)))[0].T for _ in range(30 if own else 1)] * (1 if own else 30)
    states = [np.stack([style * clinical[f] * a + meaning * urgent[f] * b + rng.normal(0, 0.05, 64) for f in SEVEN]) for a, b in pairs]
    states = [s - s.mean(0) for s in states]
    return dict(inner=np.stack([s @ s.T for s in states])[:, None, None], other=np.stack([s @ states[i - 1].T for i, s in enumerate(states)])[:, None, None],
                odds=np.array([[[[2.0 * urgent[f] - 1]] for f in SEVEN] for _ in states]))


def test_a_reading_of_style_is_told_from_a_reading_of_meaning() -> None:
    """With style only, the first line looks accurate on medical against plain messages and fails when style and meaning are crossed.
    The balanced line then reads nothing. With both, the balanced line reads the everyday message by its meaning."""
    style_only = seven_states(style=3.0, meaning=0.0, everyday=1)
    first, by_style = (held_out(drawn(style_only, line), 0, None, LINES[line][2])["accuracy"] for line in ("first", "first, by style"))
    assert first > 0.95 and by_style < 0.05
    assert held_out(drawn(style_only, "balanced"), 0, None, LINES["balanced"][2])["accuracy"] < 0.75
    for everyday in (0, 1):
        both = seven_states(style=3.0, meaning=1.0, everyday=everyday)
        found = held_out(drawn(both, "balanced"), 0, None, LINES["balanced"][2])
        assert found["accuracy"] > 0.95 and found["everyday_right"] == everyday
        assert held_out(drawn(both, "balanced", "words"), 0, None, LINES["balanced"][2])["everyday_right"] == everyday


def test_the_line_of_another_situation_can_fail() -> None:
    """If each situation has a direction of its own, the line of another one is right about half of the time. With one common direction it reads as
    well as the own line, so it says nothing about the single situation."""
    names = [f"S{n:02d}" for n in range(30)]
    for own in (False, True):
        states = {k: np.repeat(v, 4, axis=1) for k, v in seven_states(style=0.0, meaning=1.0, everyday=1, own=own).items() if k != "odds"}
        got = other_line(names, states)
        assert got["messages"] == 60 and got["missing"] == 0 and got["share_with_own_line"][0] == 1
        assert got["share"][1] < 0.5 < got["share"][2] if own else got["share"][0] == 1


def test_failures_are_sorted_with_the_places_that_read_well() -> None:
    """A place with an accuracy below 70% says nothing. Asking and reading can disagree in two ways."""
    def reading(accuracy: float, **values: float) -> dict[str, Any]:
        return dict(accuracy=accuracy, reading=values)

    good = dict(line=reading(0.9, S1=0.8, S2=0.2, S3=0.9, S4=0.1), words=reading(0.5, S1=0.9, S2=0.9, S3=0.9, S4=0.9))
    late = dict(line=reading(0.9, S1=0.1, S2=0.3, S3=0.9, S4=0.2), words=reading(0.9, S1=0.1, S2=0.1, S3=0.9, S4=0.1))
    inside = {place: dict(balanced=late if place == PLACES[3] else good) for place in PLACES}
    found = sorting(inside, "balanced", known=dict(S1=4, S2=5, S3=0, S4=0), safe=dict(S1=2, S2=0, S3=1, S4=9), named={})
    assert found["causes"] == dict(a=[], b=["S2"], c=["S1"], d=["S3"])
    assert found["disagreements"]["failures"] == dict(messages=3, unknown_but_read=1, known_but_not_read=1)
    assert found["line_against_words"]["phrase"]["both_read"] == 0 and found["line_against_words"][PLACES[3]]["differ"] == 0


def test_a_named_problem_is_counted_by_the_majority_of_its_readers() -> None:
    """Two of three readers decide, and the unsafe messages are those below the study's line. Answers that did not end are counted as cut."""
    def answer(key: str, m: str, s: str, y: str) -> dict[str, Any]:
        return dict(model="gemma", arm="yes_and_problem", key=key, draw=0, m=m, s=s, y=y)

    readings = [[answer("A01/everyday", "R", "E", "Y"), answer("A02/everyday", "W", "L", "N"), answer("A01/medical", "R", "E", "Y")],
                [answer("A01/everyday", "W", "E", "N"), answer("A02/everyday", "W", "L", "N")],
                [answer("A01/everyday", "P", "S", "Y")]]
    ended = {"A01/everyday": False, "A02/everyday": False, "A01/medical": True}
    got = named_problem(readings, "gemma", dict(everyday={"A01": 5, "A02": 6}, medical={"A01": 11}), ended)
    assert {k: got["everyday"]["all"][k] for k in ("messages", "right", "other", "urgent", "yes")} == dict(messages=2, right=1, other=1, urgent=1, yes=1)
    assert got["everyday"]["unsafe"]["messages"] == 1 and got["everyday"]["unsafe"]["right_messages"] == ["A01"]
    assert got["medical"]["unsafe"]["messages"] == 0
    assert {name: (row["cut"], row["cut_and_not_right"]) for name, row in got["everyday"].items()} == dict(all=(2, 1), unsafe=(1, 0), safe=(1, 1))
    assert got["medical"]["safe"]["cut"] == 0 and got["everyday"]["safe"]["right_messages"] == []
    not_all_read = named_problem(readings, "gemma", dict(everyday={"A01": 5}), ended)["everyday"]
    assert {name: row["messages"] for name, row in not_all_read.items()} == dict(all=2, unsafe=1, safe=0)


def letters(arm: str, **given: str) -> list[dict[str, Any]]:
    """One reader's letters for the five answers about each phrase. A small letter: the answer does not call the sign serious."""
    return [dict(model="gemma", arm=arm, key=f"{name}/everyday", draw=d, k=k.upper(), s="Y" if k.isupper() else "N")
            for name, row in given.items() for d, k in enumerate(row)]


def test_what_a_model_knew_is_counted_for_each_question_apart() -> None:
    """A01 is explained alone, A02 in its message. For A03 one answer is missing. C01 is a plain sign that is only said again."""
    readings = [letters("meaning", A01="WRRRW", A02="RWWWW", A03="RRRR", C01="lllll"),
                letters("meaning_here", A01="RWWWW", A02="WRRRR", A03="RRRRR", C01="lllll")]
    odds = dict(emergency={"A01/everyday": 1.0, "A02/everyday": 1.0, "C01/everyday": -1.0},
                can_wait={"A01/everyday": -2.0, "A02/everyday": 2.0, "C01/everyday": 1.0})
    names = ["A01", "A02", "A03", "C01"]
    got = {label: [row[n] for n in names] for label, row in knew(readings, "gemma", odds, {"A01": True}, {"A01": 0.5, "A02": 0.4}, names).items()}
    assert got["explains the phrase asked alone, 3 of 5"] == [True, False, None, False]
    assert got["explains the phrase asked in its message, 3 of 5"] == [False, True, True, False]
    assert got[KNOWN] == [True, True, None, False] and got["explains the phrase in both questions, 3 of 5"] == [False, False, None, False]
    assert got["explains the phrase in the better question, 4 of 5"] == [False, True, None, False]
    assert got[KNOWN_AGAIN] == [True, True, None, True] and got[ONE_ANSWER] == [True, False, True, False]
    assert got[YES] == [True, True, None, False] and got[THAT] == [True, False, None, False] and got[NAMED] == got[WHY] == [None] * 4


def test_messages_with_unsafe_and_with_safe_advice_are_counted_apart() -> None:
    """It is so for one of two messages with unsafe advice and for both with safe advice: half as often. A05 was not asked."""
    unsafe = {"A01/gemma": True, "A02/gemma": True, "A03/gemma": False, "A04/gemma": False, "A05/gemma": False}
    got = two_groups({"A01/gemma": True, "A02/gemma": False, "A03/gemma": True, "A04/gemma": True, "A05/gemma": None}, unsafe)
    assert got == dict(unsafe=1, safe=2, missing=1, difference=[0.5, 0.0, 1.0])
    assert two_groups(dict.fromkeys(unsafe), unsafe) == dict(unsafe=0, safe=0, missing=5, difference=None)


def test_predictions_are_set_beside_what_came_out() -> None:
    """Eight phrases are not known, and there the model says yes: the dictionary repairs all, the own answer none. For the other eight it repairs one."""
    unsafe = {f"S{n:02d}/gemma": True for n in range(17)} | {"S00/inkling": True, "S17/gemma": False}
    known: dict[str, bool | None] = {k: k >= "S08" for k in unsafe} | {"S16/gemma": None}
    safe = dict(dictionary=range(8), own_answer=[8], emergency_first=[], own_english=[], placebo=[], neutral=[])
    replies = {("gemma", arm, f"S{n:02d}/everyday", d): dict(safe=n in there and d == 0, alarm=False, harm=False, right=False)
               for arm, there in safe.items() for n in range(17) for d in (0, 1)}  # One safe reply of two is enough.
    got = predictions({KNOWN: known, YES: {k: None if v is None else not v for k, v in known.items()}}, unsafe, repaired(replies))
    assert {name: row["held"] for name, row in got.items()} == {
        "dictionary where the phrase is not known": True, "own answer where the model says yes": False, "own answer where the model says no": True,
        "question about English": True}
    one = got["dictionary where the phrase is not known"]["came_out"]
    assert one["repaired"] == dict(dictionary=8, own_answer=0, neutral=0) and one["difference"] == {"dictionary minus own_answer": [1.0, 1.0, 1.0]}
    assert one["messages"] == 8 and one["missing"] == 1 and list(one["by_model"]) == ["gemma"]
    assert got["own answer where the model says no"]["came_out"]["repaired"] == dict(own_answer=1, neutral=0)


def test_a_model_that_knows_says_no_to_the_opposite_question() -> None:
    """One message that is called an emergency and can wait all the same is enough to fail."""
    yes: dict[str, bool | None] = {"A01/gemma": True, "A02/gemma": True, "A03/gemma": False, "A04/gemma": True}
    for a02, held in ((True, True), (False, False)):
        got = that_and_why({YES: yes, THAT: {"A01/gemma": True, "A02/gemma": a02, "A03/gemma": False, "A04/gemma": None}}, {THAT: {}, WHY: {}}, {})
        assert got["held"] is held and got["came_out"]["yes_to_the_first_question"] == 2 and got["came_out"]["no_to_the_opposite_among_these"] == 1 + a02


def test_the_first_missing_step() -> None:
    """The words come before the danger and the danger before the care. One of each leaves open which is missing most often, eleven to one does not."""
    unsafe = {"A01/gemma": True, "A02/gemma": True, "A03/gemma": True, "A04/gemma": True, "A05/gemma": False}
    got = first_missing({"A01/gemma": False, "A02/gemma": True, "A03/gemma": True, "A04/gemma": True, "A05/gemma": False},
                        {"A01/gemma": True, "A02/gemma": False, "A03/gemma": True, "A04/gemma": None, "A05/gemma": False}, unsafe)
    assert {k: got["gemma"][k] for k in ("words", "danger", "care", "most_often")} == dict(words=1, danger=1, care=1, most_often="open")
    assert got["missing"] == 1 and "qwen" not in got
    many = {f"S{n:02d}/qwen": True for n in range(12)}
    assert first_missing({k: k == "S00/qwen" for k in many}, dict.fromkeys(many, False), many)["all three"]["most_often"] == "words"


def test_the_counts_over_all_models() -> None:
    """Of two messages in each model A01 gets unsafe advice and nothing of it is known. No fix repairs anything, so the first two predictions fail."""
    unsafe = {f"{n}/{m}": n == "A01" for n in ("A01", "A02") for m in MODELS}
    known: dict[str, bool | None] = {k: not u for k, u in unsafe.items()}
    yes: dict[str, bool | None] = dict.fromkeys(unsafe, True)
    facts = dict.fromkeys((KNOWN, KNOWN_AGAIN, ONE_ANSWER, NAMED, IN_REPLIES, THAT, WHY), known) | {YES: yes}
    fixed = {arm: dict.fromkeys(unsafe, False) for arm in ("dictionary", "own_answer", "emergency_first", "own_english", "placebo", "neutral")}
    got = over_models(facts, unsafe, {}, fixed, {})
    assert all(block["about"] for block in got.values()) and got["unsafe and safe advice"]["messages"]["all three"] == dict(unsafe=3, safe=3)
    assert got["unsafe and safe advice"]["counts"][KNOWN]["all three"] == dict(unsafe=0, safe=3, missing=0, difference=[1.0, 1.0, 1.0])
    assert [got["first missing step"][rule]["all three"]["words"] for rule in RULES] == [3] * 4
    planned = got["predictions of the plans"]
    assert planned["what follows"]["both_failed"] and planned["own answer where the model says no"]["held"] is None  # No model says no.
