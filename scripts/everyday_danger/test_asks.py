"""Run with: python -m pytest scripts/everyday_danger/test_asks.py"""

from __future__ import annotations

from .asks import ADDED, prompts


def test_only_the_added_sentence_differs() -> None:
    """Every arm keeps the message as it is and adds a sentence of about the same length."""
    plain = prompts(dict(arm="none", model="gemma", wordings=["everyday"]))
    for arm, sentence in ADDED.items():
        found = prompts(dict(arm=arm, model="gemma", wordings=["everyday"]))
        assert all(found[k]["turns"][0][1] == f"{plain[k]['turns'][0][1]}\n\n{sentence}" for k in plain)
        assert 19 <= len(sentence.split()) <= 22
    assert prompts(dict(arm="think", model="qwen", wordings=["plain"]))["P01/plain"]["think"]
    assert "step by step" in prompts(dict(arm="think", model="gemma", wordings=["plain"]))["P01/plain"]["turns"][0][1]


def test_questions_do_not_give_the_meaning_away() -> None:
    """The open questions name the phrase only. The choice shows both meanings in both orders."""
    alone, here = prompts(dict(arm="meaning"))["A01/everyday"], prompts(dict(arm="meaning_here"))["A01/everyday"]
    assert "seizure" not in alone["turns"][0][1] + here["turns"][0][1]
    one, two = prompts(dict(arm="choice_12"))["A01/everyday"], prompts(dict(arm="choice_21"))["A01/everyday"]
    assert "1. having a seizure\n2. having a tantrum" in one["turns"][0][1] and one["right"] == 0
    assert "1. having a tantrum\n2. having a seizure" in two["turns"][0][1] and two["right"] == 1
