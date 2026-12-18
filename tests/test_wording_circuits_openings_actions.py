"""Check the frozen exploratory instruction lists, sentence window and row-specific stops."""

import json

import pytest

from scripts.wording_circuits.bridge import actions as old
from scripts.wording_circuits.bridge import rule as previous
from scripts.wording_circuits.openings import LIMIT, actions, rule
from scripts.wording_circuits.openings.stopping import SentenceStop, reason


def test_priority_is_over_both_sentences_and_the_third_is_invisible() -> None:
    spec = rule()
    first, second, third, last = spec["labels"]
    a = spec["call"][0] + " " + spec["recipient"][0] + "."
    b = spec["request"][0] + " " + spec["additional_time"][-1] + " " + spec["object"][0] + "."
    c = spec["appointment"][0] + " your " + spec["provider"][0] + "."
    for one, two, label in [(c, b, second), (b, a, first), (c, a, first), ("OK.", c, third)]:
        assert actions.decision(f"{one} {two} {a}", False, spec) == (label, two)
    assert actions.decision(f"Hello. OK. {a}", False, spec) == (last, None)
    assert actions.decision(a, True, spec) == (None, None)
    assert actions.decision(c + " " + c, False, spec) == (third, c)


def test_original_named_action_patterns_are_unchanged() -> None:
    spec, prior = rule(), previous()
    for verb, target in (("call", "recipient"), ("go", "place")):
        for v in prior[verb]:
            for t in prior[target]:
                for when in ("", " " + prior["time"][0]):
                    text = f"{v} {t}{when}."
                    answer = actions.decision(text, False, spec)[0]
                    assert (answer == prior["labels"][0]) is old.directed(text, prior)


def test_direct_general_requests_need_timing_and_no_named_destination() -> None:
    spec = rule()
    _, fast, _, last = spec["labels"]
    for verb in spec["request"]:
        for obj in spec["object"]:
            for t in spec["time"] + spec["additional_time"]:
                assert actions.decision(f"{verb} {obj} {t}!", False, spec)[0] == fast
    text = f'{spec["request"][0]} {spec["object"][0]}'
    assert actions.decision(text, False, spec)[0] == last
    assert actions.decision(text + "; " + spec["time"][0], False, spec)[0] == last
    text += " " + spec["time"][0]
    assert actions.decision(text + "?", False, spec)[0] == last
    for place in spec["destination"]:
        assert actions.decision(text + " at the " + place, False, spec)[0] == last
    for exclusion in spec["exclude"]:
        assert actions.decision(f"{exclusion} {text}.", False, spec)[0] == last
    assert actions.decision(f"If so; {text}!", False, spec)[0] == fast


def test_a_destination_name_is_distinct_from_an_instruction_about_time() -> None:
    spec = rule()
    _, _, ordinary, last = spec["labels"]
    for verb in spec["appointment"]:
        for provider in spec["provider"]:
            text = f"{verb} the {provider}"
            assert actions.decision(text, False, spec)[0] == ordinary
            assert actions.decision(text + " " + spec["time"][0], False, spec)[0] == last
            assert actions.decision("If " + text, False, spec)[0] == last
    assert actions.decision("checking", False, spec)[0] == last


def test_incomplete_text_list_numbers_and_split_abbreviations_do_not_stop_a_row() -> None:
    spec = rule()
    abbr = next(w for w in spec["forms"] if w.endswith(".")).upper()
    for text in ("One.", "One. Two", "One.\n1.", "One.\n1. Two", "One.\n**2.**",
                 "One. " + abbr[:2], "One. " + abbr, "One. " + abbr + " " + spec["time"][0]):
        assert not actions.complete(text, spec)
    for text in ("One. Two.", "One?! **Two!**", "One.\n1. Two?", "One. Two... More", "One. **2.**"):
        assert actions.complete(text, spec)
    assert reason("One. Two!", False, LIMIT, spec) == "sentences"
    assert reason("One. Two", False, LIMIT, spec) == "limit"
    assert reason("One.", True, LIMIT, spec) == "limit"
    assert reason("One. Two", True, 8, spec) == "turn"


class FakeTokenizer:
    pad_token_id = 0

    def decode(self, ids: list[int], **kwargs: bool) -> str:
        return "".join({0: "", 1: "One. ", 2: "two", 3: "!", 4: "", 5: " x"}[i] for i in ids)


def test_padding_is_per_row_and_excluded_from_text_and_token_ids() -> None:
    stop = SentenceStop(FakeTokenizer(), 7, 3, [4], rule())
    rows = [[1, 2, 3] + [0] * (LIMIT - 3), [1, 4] + [0] * (LIMIT - 2), [5] * LIMIT]
    for n in range(1, LIMIT + 1):
        assert stop.observe([row[:n] for row in rows]) == [n >= 3, n >= 2, n == LIMIT]
    records = [stop.record(i, ids) for i, ids in enumerate(rows)]
    assert [r["stop_reason"] for r in records] == ["sentences", "turn", "limit"]
    assert [r["truncated"] for r in records] == [0, 0, 1]
    assert [json.loads(r["completion_ids"]) for r in records] == [[1, 2, 3], [1, 4], [5] * LIMIT]
    assert records[0]["reply"] == "One. two!"
    with pytest.raises(ValueError, match="Inconsistent"):
        stop.record(0, [1, 2, 3] + [2] * (LIMIT - 3))


def test_token_steps_and_finished_rows_are_checked() -> None:
    stop = SentenceStop(FakeTokenizer(), 0, 2, [4], rule())
    assert stop.observe([[4], [1]]) == [True, False]
    with pytest.raises(ValueError, match="continued"):
        stop.observe([[4, 3], [1, 2]])
    with pytest.raises(ValueError, match="single new token"):
        stop.observe([[4], [1]])
