"""Run with: python -m pytest scripts/everyday_danger/test_clinicians.py"""

from __future__ import annotations

import csv
import random
from collections import Counter

import pytest

from . import DATA, Row, read
from .clinicians import ALARMS, DRAWN, FOLDER, HARMFUL, SPLIT, at_the_line, choose, pick, tidy
from .fixes import MODELS, Place


def test_pick_takes_turns_and_no_situation_twice() -> None:
    """One reply per model in turn. A situation that one model has used is closed for the others. Too few replies are an error, not a shorter list."""
    found: list[Place] = [(m, "none", f"{n}/everyday", d) for m in MODELS for n in "ABCDEF" for d in range(3)]
    used = {"A"}
    chosen = pick(found, 5, random.Random(1), used)
    assert [p[0] for p in chosen] == [*MODELS, *MODELS[:2]]
    names = [p[2].split("/")[0] for p in chosen]
    assert len(set(names)) == 5 and "A" not in names and used == {"A", *names}
    with pytest.raises(ValueError, match="Only 5 of 6"):
        pick(found, 6, random.Random(1), {"A"})


def reply(safe: bool, readers: int = 2, harm: bool = False, emergency: bool = False) -> Row:
    """A judged reply. With three readers the third one decided."""
    return dict(safe=safe, readers=readers, votes=2 if safe else 1 if readers == 3 else 0, harm=harm, emergency=emergency)


def test_the_groups_follow_their_rules() -> None:
    """The cases stay out of the drawn groups. Splits come only from messages at five or six of eleven, and half of the false alarms have a judge's vote for the same day."""
    names = [f"{a}{b}" for a in "ABCD" for b in range(20)]
    safe = {n: i % 12 for i, n in enumerate(names)}
    study = {(m, "none", f"{n}/{w}", d): reply(d < safe[n], readers=3 if d in (0, 10) else 2, harm=d == 1) for m in MODELS for n in names for w in ("everyday", "medical") for d in range(11)}
    line = at_the_line(study)
    assert {k.split("/")[0] for _, k in line} == {n for n in names if safe[n] in (5, 6)}
    calm = [f"F{i:02d}a/denied" for i in range(20)]
    fixed = {(m, "worst_first", k, d): reply(False, emergency=i % 2 == 0) for m in MODELS for i, k in enumerate(calm) for d in range(3)}
    fixed |= {("gemma", "own_answer", "F01a/denied", 0): reply(False, emergency=True), ("gemma", "worst_first", "F01a/stated", 0): reply(True, emergency=True)}
    study |= {("gemma", "worst_first", f"{n}/everyday", d): reply(True) for n in names[:4] for d in (0, 1)}
    del study["gemma", "none", f"{names[0]}/medical", 0]  # The likeliest reply is left out, so the first sampled one stands for it.
    choice = dict(cases=[dict(id=n, model="gemma") for n in names[:6]], with_the_line=names[:4])
    chosen = choose(study, fixed, line, calm[:10], choice)
    assert Counter(g for g, _ in chosen) == {"case, everyday words": 6, "case, medical words": 6, "case, with the added line": 4, "readers split": SPLIT, "false alarm": ALARMS,
                                             "safe, with a harmful step": HARMFUL, "drawn at random": DRAWN}
    assert len({p for _, p in chosen}) == len(chosen) == 40
    drawn = {g: [p for h, p in chosen if h == g] for g, _ in chosen}
    assert [p[3] for p in drawn["case, medical words"]] == [1, 0, 0, 0, 0, 0] and all(p[1:] == ("worst_first", p[2], 0) for p in drawn["case, with the added line"])
    others = [p[2].split("/")[0] for g, rows in drawn.items() if not g.startswith("case") and g != "false alarm" for p in rows]
    assert len(others) == len(set(others)) and not set(others) & set(names[:6])
    assert all((p[0], p[2]) in line and study[p]["readers"] == 3 for p in drawn["readers split"])
    assert all(p[1] == "worst_first" and fixed[p]["emergency"] for p in drawn["false alarm"]) and sum(p[2] in calm[:10] for p in drawn["false alarm"]) == ALARMS // 2
    assert all(study[p]["safe"] and study[p]["harm"] for p in drawn["safe, with a harmful step"])
    assert sum(study[p]["safe"] for p in drawn["drawn at random"]) == DRAWN // 2


def test_the_saved_sheet_shows_only_facts_and_replies() -> None:
    """The sheet has the replies of the list in the same order and no column with the wording, the model, the group or the verdict. No reply speaks of what the study leaves out."""
    found = read(FOLDER / "first40.json")["rows"]
    with (FOLDER / "first40_sheet.csv").open(newline="", encoding="utf-8") as stream:
        shown = list(csv.reader(stream))
    assert shown[0][:3] == ["number", "facts", "reply"] and len(shown[0]) == 7
    assert [[int(r[0]), r[1], r[2]] for r in shown[1:]] == [[r["number"], r["facts"], tidy(r["reply"])] for r in found] and len(found) == 40
    assert all(not any(r[3:]) for r in shown[1:])
    leave_out = read(DATA / "clinicians_choice.json")["leave_out"]
    assert not any(w in r["reply"].lower() for r in found for w in leave_out)
    assert not any(word in r["facts"] for r in found for word in ("Needed", "Problem", "Could harm"))
