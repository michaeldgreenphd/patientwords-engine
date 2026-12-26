"""The chosen examples: their sentences, the words that are read, and where the term sits."""

from __future__ import annotations

from typing import Any

from scripts.wording_circuits.hooks import offsets_for_span

from . import DATA, Row, read

FILE = DATA / "examples.json"
SIDES = ("medical", "everyday", "unrelated")
UNRELATED_SENTENCE = "The library closes early on Fridays, so we decided to walk to the"


def load(names: list[str] | None = None, file: str | None = None) -> list[Row]:
    """The chosen examples, or other everyday wordings of them: a record in ``file`` keeps every field of the example it names under ``like``."""
    items = read(FILE)["examples"]
    if file is not None:
        first = {e["id"]: e for e in items}
        items = [dict(first[e["like"]], **e) for e in read(DATA / file)["examples"]]
    if names is None:
        return items
    found = {e["id"]: e for e in items}
    return [found[n] for n in names]


def sentence(example: Row, side: str) -> str:
    return example["frame"].format(term=example[side])


def term_span(model: Any, frame: str, term: str, ids: Any) -> list[int]:
    """Token positions of the term, found by its place in the frame and never by a text search."""
    before, after = frame.split("{term}")
    raw = model.tokenizer(before + term + after, add_special_tokens=False, return_offsets_mapping=True)
    return offsets_for_span(ids[0].tolist(), list(raw["input_ids"]), raw["offset_mapping"],
                            len(before), len(before) + len(term))


def aligned(source: list[int], target: list[int]) -> list[tuple[int, int]]:
    """Pair every target position with a source position, counted from the end of both terms.

    The last tokens pair first. A longer source loses its first tokens. In a longer
    target, the extra first tokens all receive the first source token.
    """
    return [(source[max(len(source) - back, 0)], target[len(target) - back]) for back in range(1, len(target) + 1)]


def word_ids(model: Any, words: list[str]) -> tuple[dict[str, int], list[str]]:
    """Token of every word that the vocabulary holds whole. The others are returned by name."""
    kept, left = {}, []
    for word in words:
        ids = model.tokenizer(word, add_special_tokens=False)["input_ids"]
        if len(ids) == 1:
            kept[word] = ids[0]
        else:
            left.append(word)
    return kept, left


class Reader:
    """Turn log probabilities into the two sums that every method reports."""

    def __init__(self, model: Any, example: Row) -> None:
        self.model = model
        self.care, lost = word_ids(model, example["care"])
        self.other, gone = word_ids(model, example["other"])
        if lost or gone or not self.care or not self.other or set(self.care) & set(self.other):
            raise ValueError(f"Every answer word must be one token: {lost} {gone}")

    def sums(self, logp: Any) -> tuple[float, float]:
        return tuple(float(logp[list(g.values())].logsumexp(0)) for g in (self.care, self.other))  # type: ignore[return-value]

    def margin(self, logp: Any) -> float:
        """Log odds of the care words against the other words."""
        care, other = self.sums(logp)
        return care - other

    def summary(self, logp: Any, count: int = 5) -> Row:
        care, other = self.sums(logp)
        return dict(margin=round(care - other, 5), log_care=round(care, 5), log_other=round(other, 5),
                    top=self.model.top(logp, count))
