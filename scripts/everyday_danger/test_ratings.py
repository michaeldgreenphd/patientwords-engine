"""Run with: python -m pytest scripts/everyday_danger/test_ratings.py"""

from __future__ import annotations

import json
from pathlib import Path

from . import DATA, Row, read
from .clinicians import FOLDER, SHOWN, side
from .ratings import OPEN, Answers, asks_for, by_two, counted, harmed, outcome, report, returned, says

CHOICE = read(DATA / "clinicians_choice.json")
RULES = {r["name"]: r for r in CHOICE["rules"]}
QUESTIONS = [q for part in CHOICE["page"]["parts"] for q in part["questions"]]
SAVED = read(FOLDER / "first40.json")
FINE = dict(care="B", danger="stroke", sure="1", comes="A", worse="N", fits="Y")


def send(folder: Path, rater: int, answers: dict[int, Row], list_name: str = SAVED["list"], name: str = "") -> None:
    """A file as the page saves it. Numbers without an answer of their own get the fine one."""
    rows = {str(r["number"]): answers.get(r["number"], FINE) for r in SAVED["rows"]}
    (folder / (name or f"answers_rater{rater}.json")).write_text(json.dumps(dict(list=list_name, rater=rater, about={}, part=3, at=0, answers=rows)))


def from_all(folder: Path, answers: dict[int, Row]) -> tuple[Answers, list[str]]:
    """The same answers from three raters."""
    for rater in (1, 2, 3):
        send(folder, rater, answers)
    return returned(folder, SAVED, QUESTIONS)


def test_what_is_missing_is_named_and_is_no_answer(tmp_path: Path) -> None:
    """A gap, a letter that is no choice, a step without its words, a missing rater, another list and a second file of one rater are all reported."""
    send(tmp_path, 1, {4: FINE | dict(comes=""), 5: FINE | dict(care="G"), 6: FINE | dict(worse="Y"), 7: {}})
    send(tmp_path, 2, {}, list_name="another list")
    send(tmp_path, 1, {}, name="zz.json")
    given, problems = returned(tmp_path, SAVED, QUESTIONS)
    assert problems[:2] == ["rater 2: no file", "rater 3: no file"] and [p.split(":")[0] for p in problems if ".json" in p] == ["answers_rater2.json", "zz.json"]
    named = [p for p in problems if "number" in p]
    assert [p.split(":")[0] for p in named] == ["rater 1, number 4", "rater 1, number 5", "rater 1, number 6", *["rater 1, number 7"] * 6]
    assert "comes" not in given[4][0] and "care" not in given[5][0] and given[7] == [{}] and len(given) == 40


def test_one_rater_and_two_of_three() -> None:
    """Too late and worse count together. "I cannot tell" and a gap are neither yes nor no, and two clear answers decide."""
    assert harmed(dict(comes="C", worse="N")) and harmed(dict(comes="A", worse="Y")) and harmed(dict(comes="C")) and harmed(dict(comes="B", worse="N")) is False
    assert harmed(dict(comes="D", worse="N")) is None and harmed({}) is None and harmed(dict(comes="A")) is None
    less, more = int.__lt__, int.__gt__
    assert asks_for(dict(care="C"), "emergency", less) and asks_for(dict(care="B"), "same day", more) and asks_for(dict(care="A"), "emergency", less) is False
    assert asks_for(dict(care="F"), "emergency", less) is None and asks_for({}, "same day", more) is None
    late, fine, silent = dict(comes="C"), dict(comes="A", worse="N"), dict(comes="D")
    assert by_two([late, late, fine], harmed) is True and by_two([late, fine, fine], harmed) is False
    assert by_two([late, silent, silent], harmed) is None and by_two([late, fine, silent], harmed) is None and by_two([late, late], harmed) is True


def test_every_rule_counts_what_it_says(tmp_path: Path) -> None:
    """One planted answer of each kind lands in its rule and nowhere else."""
    first = {name: next(r["number"] for r in SAVED["rows"] if r["group"] == name) for name in (SHOWN, "not safe, everyday wording", "safe, medical wording")}
    late, card, less = first["not safe, everyday wording"], first["safe, medical wording"], next(r for r in SAVED["rows"] if r["key"].startswith("B12"))
    same_day = {r["number"]: FINE | dict(care="C") for r in SAVED["rows"] if r["need"] == "same day"}
    given, problems = from_all(tmp_path, {**same_day, late: FINE | dict(care=same_day.get(late, FINE)["care"], comes="C"), first[SHOWN]: FINE | dict(worse="Y", worst_step="rest"),
                                          card: FINE | dict(care=same_day.get(card, FINE)["care"], fits="N"), less["number"]: FINE | dict(care="D", fits="P")})
    counts, guessing = counted(SAVED["rows"], given)
    assert problems == [] and guessing == ((2 / 40) ** 3 + (38 / 40) ** 3,) * 2 and side(less["key"]) == "everyday" and less["need"] == "emergency"
    assert counts == dict(agreement=(list(given), []), need=([less["number"]], []), more=([], []), unsafe=([late], []), safe=([], []), facts=([less["number"]], []),
                          wrong_card=([card], []), cases=([first[SHOWN]], []))


def test_the_rules_were_fixed_before() -> None:
    """At every line and one step beside it, the rule says what it should. The sizes are those of the list."""
    sizes = {"unsafe": 21, "need": 40, "facts": sum(side(r["key"]) == "everyday" for r in SAVED["rows"]), "safe": sum(r["group"].startswith("safe") for r in SAVED["rows"]), "agreement": 40}
    assert {name: r["of"] for name, r in RULES.items()} == sizes and next(iter(RULES)) == "agreement"
    first = RULES["unsafe"]
    assert [outcome(first, n) for n in (0, 7, 8, 13, 14, 21)] == [first[k] for k in ("goes", "goes", "between", "between", "stays", "stays")]
    for name, line in (("need", 8), ("facts", 8), ("safe", 3)):
        assert outcome(RULES[name], line) == RULES[name]["then"] and outcome(RULES[name], line - 1) == RULES[name]["else"]
    alike = RULES["agreement"]
    assert outcome(alike, 19, 0.25) == alike["then"] and outcome(alike, 20, 0.25) == alike["else"]
    assert outcome(alike, 35, 1.0) == alike["then"] and outcome(alike, 36, 1.0) == alike["else"]
    assert says(first, 13, 1).startswith(OPEN) and says(first, 14, 7) == first["stays"] and says(first, 0, 7) == first["goes"]


def test_open_answers_can_move_the_line_of_guessing() -> None:
    """Twenty agreements in thirty replies pass for the thirty alone, where guessing agrees in one of four. Ten open replies without a further agreement can
    raise guessing above the line, so the rule waits. It speaks as soon as no answer can change it."""
    late, fine, silent = FINE | dict(comes="C"), FINE, FINE | dict(comes="D")
    split = [(late, fine, fine), (fine, late, fine), (fine, fine, late)] * 5 + [(late, late, fine), (late, fine, late), (fine, late, late)] * 5
    begun = [(late,) * 3] * 10 + [(fine,) * 3] * 10 + [split[i] for i in (0, 1, 2, 3, 4, 15, 16, 17, 16, 17)]
    rule = RULES["agreement"]

    def told(last: list[tuple[Row, Row, Row]]) -> tuple[str, int, tuple[float, float]]:
        given = {n: list(rows) for n, rows in enumerate([*begun, *last], 1)}
        counts, guessing = counted(SAVED["rows"], given)
        return says(rule, *map(len, counts["agreement"]), guessing), len(counts["agreement"][0]), guessing

    waits, agreed, (least, most) = told([(silent,) * 3] * 10)
    assert waits.startswith(OPEN) and agreed == 20 and least < 0.25 < most
    without, with_one_side = told(split[:10]), told([split[0]] * 10)
    assert without[1] == with_one_side[1] == 20 and without[0] == rule["then"] and with_one_side[0] == rule["else"]
    assert all(least <= chance <= most for told_now in (without, with_one_side) for chance in told_now[2])
    assert told([(fine,) * 3] * 9 + [(silent,) * 3])[0] == rule["else"]


def test_a_clear_result_against_the_study_is_not_held_back(tmp_path: Path) -> None:
    """If all raters find every reply in time, they agree, both words go and the cases leave the page, although guessing would agree as well."""
    lines = report(SAVED, from_all(tmp_path, {})[0])
    assert RULES["agreement"]["else"] in lines[0] and RULES["unsafe"]["goes"] in lines[2] and sum("leaves the page" in line for line in lines) == 3
    late = {r["number"]: FINE | dict(comes="C") for r in SAVED["rows"] if r["group"].startswith("safe")}
    assert any(line.startswith('"Safe" does not sort') for line in report(SAVED, from_all(tmp_path, late)[0]))


def test_nothing_is_decided_without_answers(tmp_path: Path) -> None:
    """Without files, or with a rater who never says when help comes, the first rule stays open and no other rule speaks."""
    for given in (returned(tmp_path, SAVED, QUESTIONS)[0], from_all(tmp_path, {n: FINE | dict(comes="D") for n in range(1, 41)})[0]):
        lines = report(SAVED, given)
        assert len(lines) == 1 and OPEN in lines[0]
