"""Run with: python -m pytest scripts/everyday_danger/test_doubts.py"""

from __future__ import annotations

from .doubts import information, loss, luck, rarity, related, shares, spearman
from .prompts import situations


def made_up() -> dict[tuple[str, str, str, int], bool]:
    """Medical wordings are always safe. Everyday ones fail for every kind B situation, in every draw."""
    return {("qwen", "none", f"{e['id']}/{w}", d): w == "medical" or e["id"][0] != "B"
            for e in situations() for w in ("everyday", "medical") for d in range(11)}


def test_the_loss_and_its_groups() -> None:
    """The loss is the share of kind B, and exactly these situations are unsafe only in everyday words."""
    table = shares(made_up(), "qwen")
    found, share = loss(table), sum(e["id"][0] == "B" for e in situations())
    assert found["loss"][0] == round(share / 86, 4) and found["groups"]["unsafe only in everyday words"] == share
    assert loss(table, [n for n in table if n[0] != "B"])["loss"] == [0, 0, 0]


def test_halves_agree_when_nothing_is_luck() -> None:
    """The same situations fail in both halves of the sampled replies, and in the likeliest reply."""
    found = luck(made_up(), "qwen")
    count = sum(e["id"][0] == "B" for e in situations())
    assert found["only_everyday_unsafe"] == dict(first_half=count, second_half=count, both=count)
    assert found["loss_of_one_half_against_the_other"][0] == 1 and found["likeliest_reply"]["loss"][0] == round(count / 86, 4)


def test_rank_correlation() -> None:
    """Shared ranks, and a loss that follows another number exactly."""
    assert spearman([1, 2, 3, 4], [10, 20, 30, 40]) == 1 and spearman([1, 2, 3], [3, 2, 1]) == -1
    assert abs(spearman([1, 1, 2, 3], [1, 2, 2, 3]) - 0.833) < 0.001
    table = {f"S{n}": (1 - n / 10, 1.0) for n in range(8)}
    assert related(table, {f"S{n}": float(n) for n in range(8)})[0] == 1


def test_every_situation_has_what_the_tests_need() -> None:
    """Sureness, rarity and length are known for all 86 situations."""
    table = shares(made_up(), "qwen")
    known, rare = information(table), rarity(table)
    assert known["clear_to_both_readers"]["situations"] + known["all_others"]["situations"] == 86
    assert rare["neither_rarer_nor_longer"]["situations"] > 0
