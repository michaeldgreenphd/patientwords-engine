"""Offline examples for the exploratory depth readout."""

from . import DATA, read
from .bank import code
from .depth import facts, vocabulary


class Sample:
    def __init__(self) -> None:
        self.lex = [" abc", " alpha", "b", "c", " ", "alphabet", "abc", "d", "e"]

    def encode(self, text: str, add_special_tokens: bool) -> list[int]:
        del add_special_tokens
        if text in self.lex:
            return [self.lex.index(text)]
        if text == " alphab":
            return [1, 2]
        if text == " abcd":
            return [0, 7]
        self.lex.append(text)
        return [len(self.lex)-1]

    def decode(self, ids: list[int], skip_special_tokens: bool) -> str:
        return "".join(self.lex[i] for i in ids)


def test_distinguish_whole_piece_from_supported_prefix() -> None:
    v = vocabulary(Sample(), [["alphab"], ["abcd"]])
    assert 1 in v["widened"][0] and 1 not in v["exact"][0]
    assert 0 not in v["widened"][1]


def test_repeated_prompts_preserve_all_twelve_originals() -> None:
    items = facts()["items"]
    assert {k for k, v in items.items() if v["original"]} == {
        code(row[0]) for row in read(DATA / "facts.json")["prompts"]}
    assert sum(v["original"] for v in items.values()) == 12
