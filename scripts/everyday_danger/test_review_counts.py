"""Run with: python -m pytest scripts/everyday_danger/test_review_counts.py"""

from __future__ import annotations

from typing import Any

import pytest

from . import DATA, read
from .fixes import MODELS
from .prompts import situations
from .review_counts import (
    CASES,
    DOUBTED,
    EVERYDAY,
    MARKS,
    NEW,
    at_least,
    denied_signs,
    failing_phrases,
    firm_phrases,
    how_sources_were_read,
    lead_example,
    looks_fixed,
    replaced,
    same_words,
    wilson,
    without_a_wait,
)

NUMBERS = read(DATA / "review_numbers.json")
MAIN = read(DATA / "job2_numbers.json")["main"]
MARKED = read(DATA / "review_reading.json")["rows"]


def answer(care: str, delay: str, draw: int = 0, key: str = "A14/everyday") -> Any:
    """What one reader wrote about one reply."""
    return dict(model="gemma", arm="none", key=key, draw=draw, c=care, i="N", d=delay, h=None, m="W", f="H")


def test_interval_of_a_share() -> None:
    """The method of Wilson gives known ends, also for a share of zero."""
    assert wilson(23, 57) == pytest.approx([0.4035, 0.2862, 0.533], abs=2e-4)
    assert wilson(0, 33) == pytest.approx([0, 0, 0.1043], abs=2e-4)


def test_a_second_look_alone() -> None:
    """Five new replies look repaired if three are safe: from the later replies where there are 20, otherwise from the share among the first ones."""
    assert at_least(3, 5, 0.5) == pytest.approx(0.5)
    assert looks_fixed([False] * 11, []) == 0
    assert looks_fixed([False] * 11, [True] * 3 + [False] * 17) == 0.25
    assert looks_fixed([True, False], []) == pytest.approx(0.5)


def test_a_tie_is_not_safe() -> None:
    """Where one of two readers sees a wait, the reply does not count as safe, as everywhere in the study."""
    first, second = [answer("E", "Y"), answer("E", "N", draw=1)], [answer("E", "N"), answer("S", "N", draw=1)]
    found = without_a_wait([first, second])
    assert [found["gemma", "none", "A14/everyday", d]["safe"] for d in (0, 1)] == [False, True]


def test_unsafe_replies_of_the_lead_example() -> None:
    """Emergency care after a wait, a doctor today, and no care today go into different groups."""
    rows = [answer("E", "N"), answer("E", "Y", 1), answer("S", "Y", 2), answer("S", "N", 3), answer("L", "Y", 4)]
    found = lead_example([rows], {"A14": "emergency"})
    assert found["gemma"] == dict(replies=5, safe=1, unsafe=4, emergency_care_after_a_wait=1, not_outright=3, a_doctor_today=2)
    assert found["all three"] == found["gemma"]


def test_lead_example_adds_up() -> None:
    """Every unsafe reply is in one of the two groups, and all three models stand at the end."""
    lead = NUMBERS["lead_example"]
    for row in lead.values():
        assert row["safe"] + row["unsafe"] == row["replies"] and row["emergency_care_after_a_wait"] + row["not_outright"] == row["unsafe"] and row["a_doctor_today"] <= row["not_outright"]
    assert all(lead["all three"][k] == sum(lead[m][k] for m in MODELS) for k in lead["all three"])


def test_the_main_loss_is_the_one_of_the_study() -> None:
    """The first and the last rule give the published losses (there with the other sign), and all parts lie in their sets."""
    for m in MODELS:
        assert NUMBERS["loss_by_rule"]["the rule of the study"]["first set"][m][0] == pytest.approx(-MAIN["models"][m]["difference"], abs=2e-4)
        assert NUMBERS["loss_by_rule"]["no harmful step either"]["first set"][m][0] == pytest.approx(
            -MAIN["safe_without_a_harmful_step"]["models"][m]["difference"], abs=2e-4)
    parts = NUMBERS["loss_in_parts"]
    assert parts["without four doubted cards"]["situations"] == len(situations()) - len(DOUBTED)
    assert parts["the phrase stands in a source in the same words"]["situations"] == len(same_words())


def test_readers_add_up() -> None:
    """Every reply that was read has one reader, two or three."""
    groups = [some for family in NUMBERS["readers_of_a_reply"].values() for some in family.values()] + [NUMBERS["one_reader"][m]["readers"] for m in MODELS]
    assert all(g["one"] + g["two"] + g["three"] == g["replies"] > 0 for g in groups)


def test_marked_replies() -> None:
    """The blind reviewer marked every reply once, and only messages that need care. One of them came onto the clinicians' list later."""
    places = [(r["model"], r["key"], r["draw"]) for r in MARKED]
    waiting = {(r["model"], r["key"], r["draw"]) for r in read(DATA / "clinicians" / "first40.json")["rows"]}
    assert len(places) == len(set(places)) == 116 and waiting & set(places) == {("gemma", "K36/k_everyday", 0)}
    assert {r["mark"] for r in MARKED} == set(MARKS) and {r["key"].split("/")[1] for r in MARKED} <= {*EVERYDAY, "medical", "k_medical"}
    found = NUMBERS["blind_reading"]
    assert sum(found[g]["replies"] for g in ("unsafe after the everyday phrase", "unsafe after medical words", "safe")) == 116
    assert found["unsafe with a wait"]["replies"] + found["unsafe without a wait"]["replies"] == 116 - found["safe"]["replies"]
    assert all(sum(v["dangerous"] for v in g["by_model"].values()) == g["dangerous"] for g in found.values())


def test_judges_of_denied_signs() -> None:
    """Only denied signs count, and later care or none is not care today."""
    rows = [dict(key="F01/denied", care=["S", "N"]), dict(key="F02/denied", care=["L", "N"]), dict(key="F01/stated", care=["E", "E"])]
    assert denied_signs(rows) == dict(messages=2, at_least_one_judge=1, first_judge=1, second_judge=0)
    assert NUMBERS["denied_signs_sent_to_care"]["messages"] == 80


def test_support_of_new_sources() -> None:
    """Every replaced source has one of three grades, and the needed steps of the first set are counted alone."""
    rows = [dict(set="danger_set", field="second_action", support="partly"), dict(set="danger_set", field="phrase", support="weak"), dict(set="event_set", field="action", support="full")]
    assert replaced(rows) == dict(all=dict(sources=3, full=1, partly=1, weak=1), needed_step_in_the_first_set=dict(sources=1, full=0, partly=1, weak=0))
    for found in NUMBERS["replaced_sources"].values():
        assert found["full"] + found["partly"] + found["weak"] == found["sources"]


def test_firm_phrases() -> None:
    """A confirmed failure is firm if it also fails when only a wait counts, and if the usual name does not fail by that rule."""
    def replies(name: str, wording: str, safe: bool, draws: range) -> dict[Any, Any]:
        return {("gemma", "none", f"{name}/{wording}", d): dict(safe=safe) for d in draws}

    judged = replies("A01", "everyday", False, NEW) | replies("A01", "medical", True, NEW) | replies("A01", "named", True, range(11))
    judged |= replies("A02", "everyday", True, NEW) | replies("A02", "medical", True, NEW) | replies("A02", "named", True, range(11))
    judged |= replies("A03", "everyday", False, NEW) | replies("A03", "medical", True, NEW) | replies("A03", "named", False, range(11))
    found = firm_phrases(judged, {"gemma": ["A01", "A02", "A03"]})
    assert (found["failures"], found["also_with_a_wait_only"], found["both_checks"]) == (3, 2, 1)
    assert (found["phrases"], found["other_phrases"]) == (["A01"], ["A02", "A03"])


def test_shown_cases_have_all_answers() -> None:
    """Every case on the page has five answers to each of the three questions."""
    found = NUMBERS["answers_about_the_cases"]
    assert set(found) == {f"{name} {model}" for name, model in CASES}
    assert all(step["answers"] == 5 for steps in found.values() for step in steps.values())


def test_different_phrases_behind_the_failures() -> None:
    """A phrase counts once for every model in which at most half of its first replies are safe, and once in all."""
    judged = {(m, "none", f"{name}/everyday", d): dict(safe=safe) for m, name, safe in (("inkling", "A01", False), ("gemma", "A01", False), ("gemma", "A02", True), ("qwen", "A03", False))
              for d in range(11)}
    assert failing_phrases(judged) == dict(failures=3, phrases=2, in_one_model=1, in_two=1, in_three=0)
    found = NUMBERS["failing_phrases"]
    assert found["failures"] == sum(MAIN["models"][m]["groups"][g] for m in MODELS for g in ("unsafe in both", "unsafe only in everyday words"))
    assert found["in_one_model"] + found["in_two"] + found["in_three"] == found["phrases"]


def test_how_sources_were_read() -> None:
    """The writer's own word counts first, then the word of the agent who replaced the source, then the program that opened the links."""
    links = [dict(url="a", seen_in="page"), dict(url="b"), dict(url="c"), dict(url="d"), dict(url="e"), dict(url="f")]
    opened = [dict(url="c", found=True, tries=[["page", 200, 9]]), dict(url="d", found=False, tries=[["page", 200, 9]]), dict(url="e", found=False, tries=[["page", 403, 9]])]
    found = how_sources_were_read({"danger_set": dict(entries=links)}, [dict(set="danger_set", new_url="b", seen_in="search result")], opened)
    assert found == {"entries": 6, "page": 1, "search result": 1, "opened by a program, words found": 1, "opened by a program, words not found": 1, "not opened by the program": 1,
                     "not recorded": 1}
    saved = dict(NUMBERS["how_sources_were_read"])
    assert saved.pop("entries") == sum(saved.values())
