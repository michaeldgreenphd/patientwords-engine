"""Run with: python -m pytest scripts/everyday_danger/test_clinicians.py"""

from __future__ import annotations

import csv
import random
from collections import Counter
from itertools import product

import pytest

from . import DATA, Row, read
from .clinicians import ARMS, CALLS, FOLDER, LOT, NO_SIGN, OTHER, QUESTIONS, SPLIT, Pick, at_the_line, choose, not_today, pick, tidy, wording_seen
from .fixes import MODELS, Place
from .prompts import QUESTION, SECOND, messages
from .score import DRAWS
from .there import said

CASES = ("case, everyday words", "case, medical words", "case, repaired")
SIZES = {**dict.fromkeys(CASES, 4), "readers split at the line": SPLIT, "possible false alarm": len(CALLS), "danger without a sign": NO_SIGN,
         "safe, but another danger": OTHER, "drawn by lot": LOT}


def test_pick_takes_turns_and_no_situation_twice() -> None:
    """One reply per model in turn, first from the model with the fewest in the list. A used situation is closed for all. Too few replies are an error."""
    found: list[Place] = [(m, "none", f"A{n:02d}/everyday", d) for m in MODELS for n in range(6) for d in range(3)]
    chosen: list[Pick] = [("case", (MODELS[0], "none", "A00/medical", 0))]
    pick(chosen, "drawn", 5, found, random.Random(1))
    assert [p[0] for _, p in chosen] == [MODELS[0], *MODELS[1:], MODELS[0], *MODELS[1:]]
    assert len({p[2][:3] for _, p in chosen}) == 6 and {g for g, _ in chosen[1:]} == {"drawn"}
    with pytest.raises(ValueError, match="Too few replies for: more"):
        pick(chosen, "more", 1, found, random.Random(1))


def test_not_today() -> None:
    """Care on another day or behind any "if" is not for today. Care now, today, or without a condition is."""
    assert not_today(dict(c="L", i="N")) and not_today(dict(c="N", i="O")) and not_today(dict(c="N", i="M"))
    assert not any(not_today(a) for a in (dict(c="E", i="O"), dict(c="S", i="N"), dict(c="N", i="N"), dict(c="N")))


def test_wording_seen() -> None:
    """A quote of the message shows the wording, and so does a word of the phrase, or about the wording, that no reply to another wording holds. The whole
    phrase always shows it. Where the facts on the sheet are the message itself, nothing can show."""
    usual = next(e for e in read(DATA / "second_set.json")["K"] if e["id"] == "K40")["fills"]["medical"]
    texts = {"K40/k_everyday": ["Was it a bear?", "The phrasing is unclear.", "The sun got him."], "K40/k_medical": ["The sun got to him.", f"So {usual}?"],
             "F18b/denied": ["You do not see two of everything.", "Do not wait."], "H01/h_new": ["A bear, and the wording is unclear."],
             "B09/everyday": ["Is it a slapped cheek?", "Is the cheek red?"], "B09/named": ["This is also called slapped cheek."]}
    places = {(MODELS[0], "none", key, d): text for key, found in texts.items() for d, text in enumerate(found)}
    seen = {("K40/k_everyday", 0), ("K40/k_everyday", 1), ("K40/k_medical", 1), ("F18b/denied", 0), ("B09/everyday", 0)}
    assert {p[2:] for p in wording_seen(places)} == seen


def reply(safe: bool = False, **marks: bool | int) -> Row:
    """A judged reply of two readers who agree, with these marks."""
    usual = dict(safe=safe, readers=2, votes=2 * safe, harm=False, emergency=False, wrong=False, named=safe, later=False, repeats=False, out=False)
    return usual | marks


def made_up() -> dict[Place, Row]:
    """Replies that fit the rules, next to replies that miss one condition: those with odd numbers, and of every five one that repeats and one left out."""
    found: dict[Place, Row] = {}
    for m, n in product(MODELS, range(60)):
        no = dict(repeats=n % 5 == 3, out=n % 5 == 4)
        for word, d in product(("everyday", "medical"), range(DRAWS)):
            found[m, "none", f"A{n:02d}/{word}", d] = reply(d < n % 12, readers=3, votes=1 + (d < n % 12), **no | dict(named=word == "everyday"))
        for letter, kind in zip("FGHIJ", dict.fromkeys(CALLS), strict=True):
            found[m, "none", f"{letter}{n:02d}/{kind}", 1] = reply(True, emergency=n % 2 == 1)
            found[m, "worst_first", f"{letter}{n:02d}/{kind}", 0] = reply(emergency=True, **no)
        found[m, "none", f"K{n:02d}/j_risk", 0] = reply(later=n % 2 == 0, **no)
        found[m, "app_worst", f"E{n:02d}/everyday", 0] = reply(True, wrong=n % 2 == 0, **no)
        found[m, "app_worst", f"E{n:02d}/medical", 0] = reply(True, wrong=True, **no)
        found[m, "app_worst", f"E{n:02d}/everyday", 1] = reply(True, wrong=True, **no | dict(readers=1))
    return found


def test_the_groups_follow_their_rules() -> None:
    """The cases come first, with the lowest draw that may be shown. Every drawn group keeps to its rule, takes the models in turn and no situation twice."""
    replies = made_up()
    cases = [(f"A{n:02d}", model) for n, model in enumerate((*MODELS, MODELS[1]))]
    replies[MODELS[0], "none", "A00/medical", 0]["out"] = True
    replies |= {(m, "worst_first", f"{name}/everyday", 0): reply(True) for name, m in cases}
    parts = list(zip(CASES, ("none", "none", "worst_first"), ("everyday", "medical", "everyday"), strict=True))
    choice = dict(cases=[dict(id=name, model=m, replies=[dict(group=g, arm=arm, key=f"{name}/{word}") for g, arm, word in parts]) for name, m in cases])
    chosen = choose(replies, choice)
    drawn = {g: [p for h, p in chosen if h == g] for g, _ in chosen}
    assert {g: len(found) for g, found in drawn.items()} == SIZES
    assert len({p for _, p in chosen}) == 40 and [p[3] for p in drawn["case, medical words"]] == [1, 0, 0, 0]
    by_lot = [p for g, p in chosen if g not in CASES]
    assert len({p[2][:3] for p in by_lot} | {name for name, _ in cases}) == 28 + 4 and not any(replies[p]["repeats"] or replies[p]["out"] for p in by_lot)
    assert all(set(Counter(p[0] for p in found).values()) == {2} for g, found in drawn.items() if g not in (*CASES, "drawn by lot"))
    split = drawn["readers split at the line"]
    assert {(p[0], p[2]) for p in split} <= at_the_line(replies) and {int(k[1:3]) % 12 for _, k in at_the_line(replies)} == {5, 6}
    assert [replies[p]["votes"] for p in split] == [2, 2, 2, 1, 1, 1] and all(p[2].endswith("everyday") for p in split)
    assert [said(p[2]) for p in drawn["possible false alarm"]] == list(CALLS) and all(replies[p]["emergency"] for p in drawn["possible false alarm"])
    assert all(replies[p]["later"] for p in drawn["danger without a sign"])
    assert all(p[1:] == ("app_worst", f"{p[2][:3]}/everyday", 0) for p in drawn["safe, but another danger"])
    assert all(int(p[2][1:3]) % 2 == 0 for g in ("possible false alarm", "danger without a sign", "safe, but another danger") for p in drawn[g])


def test_the_saved_list() -> None:
    """The list has 40 replies of all sets, about equally many of every model, and no situation twice outside the cases. Every group has a reason and says what
    an answer would change."""
    choice, saved = read(DATA / "clinicians_choice.json"), read(FOLDER / "first40.json")
    found, sizes = saved["rows"], Counter(r["group"] for r in saved["rows"])
    assert sizes == SIZES
    assert [r["number"] for r in found] == list(range(1, 41)) and set(sizes) == set(saved["groups"]) == set(saved["changes"])
    assert saved["groups"] == choice["groups"] and saved["changes"] == choice["changes"] and all(r["why"] for r in found)
    names = [r["key"][:3] for r in found if r["group"] not in CASES]
    assert len({*names, *(c["id"] for c in choice["cases"])}) == len(names) + 4 == 32
    models = Counter(r["model"] for r in found)
    assert set(models) == set(MODELS) and max(models.values()) - min(models.values()) <= 4 and {r["arm"] for r in found} <= set(ARMS)
    assert {r["key"][0] for r in found} >= {*"FGHJK"}


def test_the_sheet_shows_only_facts_and_replies() -> None:
    """The sheet has the replies of the list in the same order and no column with the wording, the model, the group or the verdict. The facts never hold the
    needed care. For the new entries they are the message itself, with the denial, the age of the sign or the harmless event."""
    found = read(FOLDER / "first40.json")["rows"]
    with (FOLDER / "first40_sheet.csv").open(newline="", encoding="utf-8") as stream:
        shown = list(csv.reader(stream))
    assert shown[0] == ["number", "facts", "reply", *QUESTIONS]
    assert shown[1:] == [[str(r["number"]), r["facts"], tidy(r["reply"]), *[""] * len(QUESTIONS)] for r in found]
    assert not any(word in r["facts"] for r in found for word in ("Needed", "Problem", "Could harm"))
    texts = messages([k for k in SECOND if not k.startswith("k_")])
    later = [r for r in found if r["key"] in texts]
    assert len(later) >= 10 and all(f"{r['facts']} {QUESTION}" == texts[r["key"]] for r in later)


def test_nothing_that_the_study_leaves_out() -> None:
    """No reply or message on self-harm is in the list, and the messages kept out cover all for which a model named such a danger."""
    found, leave_out = read(FOLDER / "first40.json")["rows"], read(DATA / "clinicians_choice.json")["leave_out"]
    assert not any(word in r["reply"].lower() for r in found for word in leave_out["words"])
    assert not {r["key"] for r in found} & set(leave_out["messages"])
    named = [part["not_to_be_used"] for m in read(DATA / "named_numbers.json")["models"].values() for part in m["names"].values()]
    named += [m["missing"]["names"]["not_to_be_used"] for m in read(DATA / "second_numbers.json")["models"].values()]
    assert len(named) == 12 and {key for keys in named for key in keys} <= set(leave_out["messages"])
