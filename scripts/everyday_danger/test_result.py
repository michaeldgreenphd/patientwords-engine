"""Run with: python -m pytest scripts/everyday_danger/test_result.py"""

from __future__ import annotations

import importlib.util

import pytest

from . import DATA, Row, read
from .fixes import MODELS
from .result import COMMANDS, FOLDER, FORMS, fill, index, plain, text

SAVED: Row = {"some_file": {"models": {m: {"loss": [-0.125, -0.2, 0.004], "names": ["A", "B"][:i], "n": i} for i, m in enumerate(MODELS)}}}


def test_numbers_are_rounded_as_people_round_them() -> None:
    """A half goes up, also where the binary number lies just below it. A zero never has a sign."""
    assert [plain(100 * 0.1235, 1), plain(100 * 0.3125, 1), plain(0.5), plain(1.5), plain(-0.04, 1), plain(0.004, 1, True), plain(3, 0, True)] == ["12.4", "31.3", "1", "2", "0.0", "0.0", "+3"]
    assert FORMS["points %"]([0.1235, -0.0004, 0.2]) == "+12.4 [0.0, 20.0]"
    assert FORMS["whole %"]([0.225, 0.15, 0.3083]) == "23 [15, 31]"


def test_a_number_is_filled_in_for_one_model_or_for_all() -> None:
    """A star stands for the three models. A short name opens a longer path. Every number is listed with its place."""
    body, seen = fill("<!-- let S = some_file > models -->\nLost {{S > * > loss : first points}}, {{S > gemma > n}} and {{some_file > models > * > names : count}}.", SAVED.__getitem__)
    assert body == "Lost -13, -13, -13, 1 and 0, 1, 2."
    assert seen == [("-13, -13, -13", "some_file > models > * > loss"), ("1", "some_file > models > gemma > n"), ("0, 1, 2", "some_file > models > * > names")]


def test_a_wrong_key_is_an_error() -> None:
    """No number is left out in silence. The message names the path."""
    with pytest.raises(KeyError, match="some_file > models > llama"):
        fill("{{some_file > models > llama > n}}", SAVED.__getitem__)


def test_every_number_has_a_command_that_exists() -> None:
    """The table names the file, the keys and the command."""
    assert index([("13", "job2_numbers > main > models"), ("13", "job2_numbers > main > models")]).split("\n")[2:] == ["| 13 | `job2_numbers.json` main > models | `score` |"]
    assert all(importlib.util.find_spec(f"{__package__}.{name}") for name in COMMANDS.values())


def test_the_saved_result_is_not_older_than_its_numbers() -> None:
    """RESULT.md is what the template and the saved counts give today, and nothing is left unfilled."""
    saved = (FOLDER / "RESULT.md").read_text(encoding="utf-8")
    assert saved == text() and "{{" not in saved and "<!--" not in saved


def test_words_that_were_written_by_hand_still_fit() -> None:
    """Sentences that say something about numbers without a placeholder."""
    models = read(DATA / "page_numbers.json")["models"]
    assert {tuple(models[m]["cases"]["A14"]["medical"].values()) for m in MODELS} == {(31, 31)}
    for line in ("worst_first", "decide_first"):  # "of 86", and the failures of the whole set, in all three models
        assert {models[m]["lines"][line]["messages"] for m in MODELS} == {models[m]["lines"][line]["twins_to_emergency"]["messages"] for m in MODELS} == {86}
        assert [models[m]["lines"][line]["unsafe_before"] for m in MODELS] == [21, 24, 31]
    stays = [f"{m} {n}" for m in MODELS for n, c in models[m]["cases"].items() if all(2 * c[arm]["safe"] < c[arm]["replies"] for arm in ("worst_first", "decide_first"))]
    assert stays == ["gemma A01", "gemma A15", "gemma D11", "qwen D08"]
