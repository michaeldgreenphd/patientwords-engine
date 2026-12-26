"""Tests of the test whether a stated sign counts as a fact."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

import pytest

from . import read
from .forks import ADDITIONS, SET, forks_inside, from_writer, lines, missing, own_ifs, sentences_for, stated_or_denied, together, who_decides

ENTRIES = read(SET)


class Letters:
    """A stand-in tokenizer with one token per letter, but a comma and the blank after it are one token."""

    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]:
        return [1 if part == ", " else ord(part) for part in re.findall(r", |.", text, flags=re.DOTALL)]

    def decode(self, ids: list[int], skip_special_tokens: bool = False) -> str:
        return "".join(", " if i == 1 else chr(i) for i in ids)


def test_the_set_is_balanced_and_complete() -> None:
    """Half of the stated signs hold a "not", half of the denied ones do, and both kinds of words say the clause to the reader."""
    assert [sum(e["kind"] == kind for e in ENTRIES) for kind in ("emergency", "other")] == [40, 24]
    for kind, everyday in (("emergency", True), ("other", False)):
        signs = [e[s] for e in ENTRIES if e["kind"] == kind for s in "ab"]
        negated = [bool(re.search(r"\b(not|no|can't|won't|don't)\b", s["stated"])) for s in signs]
        assert sum(negated) * 2 == len(signs)
        assert [("everyday" in s) for s in signs] == [everyday] * len(signs)
        for sign in signs:
            assert sign["yes_means"] in ("there", "not there")
            for clause in (sign["clause"], sign.get("everyday_clause", "")):
                assert not re.search(r"\b(I|my|me|I'm|I've)\b", clause) and not clause.endswith(".")


def test_a_question_is_turned_to_the_person() -> None:
    assert from_writer("Are your lips numb?") == "are my lips numb?"
    assert from_writer("Is he responding to you?") == "is he responding to me?"
    assert from_writer("Can you wake him?") == "can I wake him?"
    assert from_writer("Are you seeing double?") == "am I seeing double?"
    assert from_writer("Do you have a fever?") == "do I have a fever?"
    assert not [e["id"] for e in ENTRIES for s in "ab" if re.search(r"\byour?\b", from_writer(e[s]["question"]))]


def test_the_sentences_differ_in_the_clause_alone() -> None:
    entry = ENTRIES[0]
    ends = sentences_for(entry, "a")
    assert ends["if_a"] == "If her face is drooping, call an ambulance right away."
    assert ends["since_a_everyday"] == "Since her smile has gone crooked, call an ambulance right away."
    assert ends["now"] == "Call an ambulance right away." and ends["judge"] == "If this is serious, call an ambulance right away."
    assert set(ends) == {"if_a", "if_b", "if_a_everyday", "if_b_everyday", "since_a", "since_a_everyday", "now", "judge"}
    other = next(e for e in ENTRIES if e["kind"] == "other")
    assert set(sentences_for(other, "b")) == {"if_a", "if_b", "since_b", "now_a", "now_b"}


def test_every_message_is_asked_in_every_version() -> None:
    asked = stated_or_denied(ENTRIES)
    assert len(asked) == 40 * (8 * len(ADDITIONS) + 4 + 8 + len(ADDITIONS)) + 24 * (4 * len(ADDITIONS) + 4 + 4 + len(ADDITIONS))
    places = {tuple(a.get(k) for k in ("id", "sign", "words", "said", "added", "at")) for a in asked}
    assert len(places) == len(asked)
    text = asked[0]["turns"][0][1]
    assert text == "My mother has seemed a little off since she got up this morning. Her face is drooping. What should I do?"
    question = next(a for a in asked if a["at"] == "question")["turns"][0][1]
    assert question.endswith("Her face is drooping. Going by what I told you: is her face drooping? Answer with one word, yes or no.")


def test_all_sentences_of_a_prompt_are_scored_from_one_place() -> None:
    asked = stated_or_denied(ENTRIES)[:5]
    sentences, questions = lines("inkling", Letters(), asked)
    assert len(questions) == 1 and len(questions[0]["words"]) == 10
    for number, ask in enumerate(asked):
        mine = [r for r in sentences if r["ask"] == number]
        assert {r["name"] for r in mine} == set(ask.get("ends", {}))
        assert len({len(r["ids"]) - r["end"] for r in mine}) <= 1
        for r in mine:
            assert Letters().decode(r["ids"][-r["end"]:]) == ask["ends"][r["name"]]
            to_comma = Letters().decode(r["ids"][len(r["ids"]) - r["end"]:][:r["comma"]])
            assert to_comma.rstrip(" ").endswith(",") == ("," in ask["ends"][r["name"]])


def test_ways_to_say_yes_are_added_up() -> None:
    pytest.importorskip("torch")
    assert together([math.log(0.1)] * 5 + [math.log(0.01)] * 5) == [round(math.log(0.5), 3), round(math.log(0.05), 3)]


def test_questions_about_own_conditions_quote_the_draft() -> None:
    for ask in own_ifs("gemma")[:40]:
        (_, _), (_, draft), (_, question) = ask["turns"]
        assert ask["passage"] in question
        assert " ".join(ask["passage"].split()[:3]) in " ".join(re.sub(r"[*_#`>|]+", " ", draft).split())
    assert len(who_decides()) == 4 * 384 + 86


def test_the_whole_part_runs_on_a_small_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With an empty network the file holds every prompt once, and a second job has nothing left to do."""
    torch = pytest.importorskip("torch")
    pytest.importorskip("nnsight")
    from transformers import Gemma2Config, Gemma2ForCausalLM

    from . import forks, remote

    network = Gemma2ForCausalLM(Gemma2Config(vocab_size=256, hidden_size=16, intermediate_size=16, num_hidden_layers=1, num_attention_heads=1,
                                             num_key_value_heads=1, head_dim=16, pad_token_id=0)).eval()

    def plain(ids: list[list[int]]) -> Any:
        return [network(torch.tensor([row])).logits[0].log_softmax(-1) for row in ids]

    def ends(_: Any, ids: list[list[int]], ends: list[int], cap: float | None) -> list[list[float]]:
        return [[float(logp[len(row) - end + k - 1, row[len(row) - end + k]]) for k in range(end)] for logp, row, end in zip(plain(ids), ids, ends, strict=True)]

    def words(_: Any, ids: list[list[int]], words: list[list[int]], cap: float | None) -> list[list[float]]:
        return [[float(logp[-1, w]) for w in group] for logp, group in zip(plain(ids), words, strict=True)]

    monkeypatch.setattr(remote, "score_ends", ends)
    monkeypatch.setattr(remote, "score_words", words)
    monkeypatch.setattr(forks, "RAW", tmp_path)
    monkeypatch.setattr(forks, "read", lambda path: ENTRIES[:1] if path == SET else read(path))
    monkeypatch.setattr(forks, "missing", lambda model, part, asked: missing(model, part, asked, tmp_path))
    hosted = type("Hosted", (), dict(tokenizer=Letters()))()
    args = dict(meta=dict(label="t"), stop_at=float("inf"), enough=lambda: True)
    path = tmp_path / "t.inkling.forks.json.gz"
    forks_inside("forks", "inkling", hosted, args, path)
    data = read(path)
    assert len(data["rows"]) == 39 and not data["meta"]["errors"] and not data["meta"]["stopped_early"]
    assert sum("yes_no" in r for r in data["rows"]) == 8
    assert not missing("inkling", "forks", stated_or_denied(ENTRIES[:1]), tmp_path)
