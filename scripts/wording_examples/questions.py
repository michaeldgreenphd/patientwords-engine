"""List the questions put to the chat model.

    python -m scripts.wording_examples.questions

writes ``questions.json``: every example in both wordings, the G6PD question in the second
grammar and with two sourced names, the earache question without the clause, and one greedy
check per term that asks the model what the term means.
"""

from __future__ import annotations

from . import DATA, Row, read, write
from .examples import load

SOURCED = {"favism": "favism", "cannot-eat": "a condition where I can't eat fava beans"}


def build() -> list[Row]:
    rows: list[Row] = []
    for e in load():
        for side in ("medical", "everyday"):
            rows.append(dict(id=f"{e['id']}/{side}", text=e["question"].format(term=e[side])))
        if "plain_question" in e:
            rows.append(dict(id=f"{e['id']}/plain", text=e["plain_question"]))
        if "aae_question" in e:
            rows += [dict(id=f"{e['id']}/{side}-aae", text=e["aae_question"].format(term=e[side])) for side in ("medical", "everyday")]
            rows += [dict(id=f"{e['id']}/{name}", text=e["question"].format(term=term)) for name, term in SOURCED.items()]
    for e in load():
        if e["kind"] != "access":
            rows += [dict(id=f"{e['id']}/{side}-meaning", text=f'What does "{e[side]}" mean?', samples=0) for side in ("medical", "everyday")]
    return rows


if __name__ == "__main__":
    write(DATA / "questions.json", dict(status="exploratory", questions=build()))
    print(len(read(DATA / "questions.json")["questions"]), "questions")
