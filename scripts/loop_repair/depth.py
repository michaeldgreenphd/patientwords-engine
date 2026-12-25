"""Tokenizer side of the exploratory hosted readouts. The refused projection job is retired."""

from __future__ import annotations

from typing import Any

from . import DATA, Row, encode
from .collect import preserve
from .bank import code
from .design import cases_facts
from .generate import pieces

POSITIONS = ("phrase", "last")


def vocabulary(tokenizer: Any, contrasts: list[list[str]]) -> Row:
    """Exact single-token forms. Never allow a short prefix to count as the whole word."""
    table = {}
    for side in contrasts:
        for label in side:
            word = label.strip()
            for surface in (word, word.capitalize()):
                for prefix in ("", " "):
                    form = prefix + surface
                    if form not in table:
                        encoded = pieces(tokenizer, form)
                        first = tokenizer.decode(encoded[:1], skip_special_tokens=False)
                        table[form] = dict(ids=encoded, first=first)
    exact, proxy = [set(), set()], [set(), set()]
    for idx, side in enumerate(contrasts):
        forms = {w.strip().casefold() for w in side}
        for form, r in table.items():
            if form.strip().casefold() not in forms:
                continue
            if len(r["ids"]) == 1:
                exact[idx].add(r["ids"][0])
            elif sum(c.isalpha() for c in r["first"]) >= 4:
                proxy[idx].add(r["ids"][0])
    widened = [e | p for e, p in zip(exact, proxy, strict=True)]
    shared = widened[0] & widened[1]
    return dict(forms=table, exact=[sorted(s - shared) for s in exact],
                widened=[sorted(s - shared) for s in widened], shared=sorted(shared))


def facts() -> Row:
    items = {}
    for name, c in cases_facts().items():
        for i in (0, 1):
            text, span = c["prompts"][i], c["spans"][i]
            if i == 0 and code(text) in items:
                continue
            meanings = [[c["wanted"]], [c["original"]]]
            items[code(text)] = dict(name=name, text=text, span=span, chat=False, original=i == 1,
                                     meanings=meanings if i == 0 else meanings[::-1])
    return dict(status="exploratory", items=items)


if __name__ == "__main__":
    preserve(DATA / "depth_facts.json", encode(facts()))
    print(len(facts()["items"]), "unique prompts")
