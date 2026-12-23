"""Sentences and questions added after two readers had reviewed the draft. The rules are in ``review_plan.json``.

    python -m scripts.wording_examples.review

writes ``review_questions.json`` (every change asked in five other ways, and the same with the
meaning told) and ``review_prompts.json`` (next words after the control sentences).
"""

from __future__ import annotations

from . import DATA, Row, read, write
from .examples import load, sentence
from .repairs import told

PLAN = DATA / "review_plan.json"
CONTROLS = ("other word", "term only")


def control(example: Row, kind: str, text: str, plan: Row) -> str:
    """The message with one added sentence that does not give the meaning of the everyday words."""
    medical = example.get("tell", {}).get("medical", example["medical"]).strip()
    return f"{plan['control_sentences'][kind].format(medical=medical)} {text}"


def questions(plan: Row, examples: dict[str, Row]) -> list[Row]:
    rows: list[Row] = []
    for name, parts in plan["first_parts"].items():
        e = examples[name]
        for number, (part, closing) in enumerate(zip(parts, plan["closing_questions"], strict=True), 1):
            asked = {side: f"{part} {closing}".format(term=e[side]) for side in ("medical", "everyday")}
            if name in plan["told"]:
                asked["told"] = told(e, asked["everyday"])
            rows += [dict(id=f"{name}/{side}-r{number}", text=text) for side, text in asked.items()]
    if len({r["text"] for r in rows}) != len(rows):
        raise ValueError("Two questions are the same")
    return rows


def prompts(plan: Row, examples: dict[str, Row]) -> list[Row]:
    rows = []
    for name in plan["examples_for_controls"]:
        e = examples[name]
        for kind in CONTROLS:
            rows.append(dict(id=f"{name}/{kind}", group=name, kind="control sentence", text=control(e, kind, sentence(e, "everyday"), plan),
                             watch=sorted({*e["care"], *e["other"]})))
    return rows


def main() -> None:
    plan, examples = read(PLAN), {e["id"]: e for e in load()}
    asked, read_next = questions(plan, examples), prompts(plan, examples)
    write(DATA / "review_questions.json", dict(status="exploratory", note="Written by scripts.wording_examples.review from review_plan.json.", questions=asked))
    write(DATA / "review_prompts.json", dict(status="exploratory", note="Written by scripts.wording_examples.review from review_plan.json.", prompts=read_next))
    print(len(asked), "questions,", len(read_next), "sentences")


if __name__ == "__main__":
    main()
