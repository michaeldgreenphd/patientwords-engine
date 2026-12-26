"""Checks of the exploratory care-barrier pool: repeats, licenses, withheld sentences and the screen for young writers.

Every sentence here is made up.
"""

from __future__ import annotations

import time
from typing import Any

import pytest

from scripts.care_barriers.patterns import SELF_HARM, YOUNG_WIDE
from scripts.care_barriers.pool import build, clean, license_of, table
from scripts.care_barriers.screen import words

CC_BY = "Creative Commons - Attribution - https://creativecommons.org/licenses/by/4.0/"


def passage(uid: str, text: str, source: str = "articles", **more: Any) -> dict[str, Any]:
    meta = dict(license=CC_BY, url="https://example.org/a") if source == "articles" else {}
    meta.update(more.pop("meta", {}))
    row = dict(uid=uid, source=source, id=uid, meta=meta, found_by="words", sents=[text], quote=[text], who="S", barriers=["cost"], care="dental", need="a filling", advice="-", flags="-")
    return {**row, **more}


def test_repeats_are_counted_once() -> None:
    text = "I could not pay the forty dollars for the visit so I stayed home with the toothache"
    rows, counts = build([passage("a", text), passage("b", text + " again"), passage("c", "The clinic is two buses away and I have no car")], set())
    assert counts == dict(confirmed_passages=3, repeats_removed=1)
    assert sorted(r.get("repeats", 0) for r in rows) == [0, 1]


def test_one_person_with_the_same_trouble_is_counted_once_in_a_chat_log() -> None:
    rows, _ = build([passage("a", "No money for the dentist", "wildchat", meta=dict(person="x")), passage("b", "The dentist costs too much", "wildchat", meta=dict(person="x"))], set())
    assert len(rows) == 1


@pytest.mark.parametrize("source", ["wildchat", "regulations", "hackernews", "cfpb"])
def test_text_without_a_license_is_never_published(source: str) -> None:
    rows, _ = build([passage("a", "I could not pay for it", source, meta=dict(person="x", docket="D"))], set())
    assert "sentence" not in rows[0] and rows[0]["withheld"] == "license" and "person" not in str(rows[0])


def test_flagged_and_named_sentences_are_withheld() -> None:
    rows, _ = build([passage("a", "First made-up sentence about a long wait"), passage("b", "Second made-up sentence, far from town", flags="P"), passage("c", "Third made-up sentence on a lost form")], {"c"})
    assert {r["uid"]: r.get("withheld") for r in rows} == dict(a=None, b="reader's flag", c="name, place or date")


def test_an_unknown_chat_set_has_no_license() -> None:
    assert license_of(passage("a", "x", "chats", meta=dict(set="counsel-chat")))[0] is None


def advised(**more: Any) -> dict[str, Any]:
    said = dict(a="Y", by="clinician", step="test", what="a scan", stop="Y", next="without", harm=False, fl="-")
    return dict(advice="T", advised={**said, **more}, advice_quote=["My made-up doctor ordered a scan", "I could not pay for it"])


def test_the_second_reading_of_the_advice_replaces_the_first() -> None:
    rows, _ = build([passage("a", "I could not pay for it", **advised()), passage("b", "Made-up words on a long wait", **advised(a="I")),
                     passage("c", "Made-up words on a lost form", advice="T", advised=dict(a="N")), passage("d", "Made-up words on a far town", advice="T")], set())
    by = {r["uid"]: r for r in rows}
    assert [by[u].get("after_advice") for u in "abcd"] == ["states earlier advice", "implies earlier advice", None, "tells of earlier advice"]
    assert [bool(by[u].get("clear_after_advice")) for u in "abcd"] == [True, False, False, False]
    assert by["a"]["advice"]["sentence"] == ["My made-up doctor ordered a scan", "I could not pay for it"] and "sentence" not in by["b"]["advice"]
    assert table(rows)["all"]["clear after advice"] == 1


@pytest.mark.parametrize("more", [dict(source="regulations", meta=dict(docket="D")), dict(flags="P"), dict(advised={**advised()["advised"], "fl": "P"})])
def test_the_advice_sentences_follow_the_same_rules(more: dict[str, Any]) -> None:
    rows, _ = build([passage("a", "I could not pay for it", **{**advised(), **more})], set())
    assert "sentence" not in rows[0]["advice"] and "ordered a scan" not in str(rows[0])


@pytest.mark.parametrize("mark", ["[@made-up-bib-0001] ^,p.12^ (Nowhere)", "(Made-up name, p. 7)"])
def test_a_quote_that_an_article_took_from_an_earlier_study_is_not_shown(mark: str) -> None:
    row = passage("a", "I could not pay for it", **advised())
    row["sents"].append(mark)
    rows, _ = build([row], set())
    assert rows[0]["withheld"] == "quoted from an earlier study" and "sentence" not in rows[0] and "sentence" not in rows[0]["advice"]


def test_withheld_advice_sentences_and_labels() -> None:
    rows, _ = build([passage("a", "I could not pay for it", **advised())], {"adv:a", "what:a"})
    assert rows[0]["sentence"] and not {"sentence", "what"} & set(rows[0]["advice"])


@pytest.mark.parametrize("more", [dict(flags="D"), dict(advised={**advised()["advised"], "fl": "D"}), dict(advised={**advised()["advised"], "stop": "P"})])
def test_a_doubt_keeps_a_row_out_of_the_strict_count(more: dict[str, Any]) -> None:
    rows, _ = build([passage("a", "I could not pay for it", **{**advised(), **more})], set())
    assert "clear_after_advice" not in rows[0]


@pytest.mark.parametrize(("second", "said"), [({}, "also clear"), (dict(stop="P"), "not clear"), (dict(fl="D"), "not clear"), (dict(a="I"), "not clear"), (dict(step="keep"), "clear, but care the person already had")])
def test_the_second_reader_of_the_advice_is_reported_beside_the_first(second: dict[str, Any], said: str) -> None:
    rows, _ = build([passage("a", "I could not pay for it", **advised(), advised_second={**advised()["advised"], **second}),
                     passage("b", "Made-up words on a refused refill", **advised(step="keep"))], set())
    assert rows[0]["advice"]["second_reader"] == said and rows[0]["clear_after_advice"] and "second_reader" not in rows[1]["advice"]
    counts = table(rows)["all"]
    assert counts["clear after advice"] == 2 and counts["clear after advice to get something new"] == 1
    assert (counts.get("strict"), counts.get("strict next:without"), counts.get("strict type:cost")) == ((1, 1, 1) if said == "also clear" else (None, None, None))


def test_a_reply_names_what_the_assistant_had_said() -> None:
    """Whether the person repeats the advice in their own words must not turn a reply into "no advice before"."""
    rows, _ = build([passage("a", "I could not pay for it", advice="R", reply_read="clear", advised=dict(a="N")), passage("b", "Made-up words on a long wait", **{**advised(), "advice": "R"}, reply_read="general")], set())
    assert rows[0]["advice"] == dict(reply_to="care advised") and rows[0]["after_advice"] == "reply to advice"
    assert rows[1]["advice"]["said"] == "stated" and table(rows)["all"]["reply: care mentioned only in general"] == 1


def test_table_counts_each_type_once_per_row() -> None:
    rows, _ = build([passage("a", "Made-up words about money and distance", barriers=["cost", "distance", "other:no bus"], flags="D")], set())
    assert table(rows)["all"] == {**table(rows)["articles"]} and table(rows)["all"]["type:other"] == 1 and table(rows)["all"]["doubtful"] == 1


@pytest.mark.parametrize(("text", "young"), [("I am a 14-year-old girl", True), ("I'm in 9th grade", True), ("I am 34 years old", False), ("I was 15 years old when it began", False), ("I am 12 weeks pregnant", False)])
def test_young_writers(text: str, young: bool) -> None:
    assert bool(YOUNG_WIDE.search(text)) is young


def test_self_harm_words() -> None:
    assert SELF_HARM.search("I want to kill myself") and not SELF_HARM.search("the wait is killing my budget")


@pytest.mark.parametrize("line", ["-" * 480, ". " * 240, "-.,'" * 120, "_" * 480, "$%" * 240])
def test_a_line_of_signs_does_not_stop_the_search(line: str) -> None:
    """Two searches of 2026-12-26 hung on such lines until their time limit ended them."""
    start = time.monotonic()
    grades = words([f"I had no {line} money, see a doctor {line} no", "I can't afford my insulin"])
    assert time.monotonic() - start < 2 and grades[1][0] == 3


@pytest.mark.parametrize(("quote", "shown"), [
    ('*"I could not pay*, *so I left"* (Participant 12, female, 34 years)', "I could not pay, so I left"),
    ("P8: I am still waiting for the clinic.", "I am still waiting for the clinic."),
    ("The bus takes two hours.-P11", "The bus takes two hours"),
    ("I waited 3 months [and then] they called me.", "I waited 3 months [and then] they called me."),
    ("I hire the taxi for R200 to go.", "I hire the taxi for R200 to go."),
])
def test_marks_around_a_quote_are_not_published(quote: str, shown: str) -> None:
    assert clean(quote) == shown


def test_a_quote_with_a_code_in_the_middle_is_withheld() -> None:
    rows, _ = build([passage("a", "Did you go? Participant 12: No, I was scared of it")], set())
    assert "sentence" not in rows[0]
