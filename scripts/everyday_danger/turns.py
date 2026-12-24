"""The second turn of the fix "ask first": the questions that the models asked, the answers, and what the person then gets.

python -m scripts.everyday_danger.turns list    questions that wait for an answer, for the writers (ask_questions.json)
python -m scripts.everyday_danger.turns build   the conversations of the next run (ask_turns.json), from the questions and ask_answers.json

Every reply of the arm `ask_first` that only asks gets a truthful answer that fits the card of its message (arm `answered`). A question
to an everyday message gets a second answer that fits the harmless meaning (arm `answered_calm`). See PLAN_FIX.md.
"""

from __future__ import annotations

import re
import sys

from . import DATA, Row, read, write
from .asks import prompts
from .cards import card
from .decks import answers, compact, rows
from .prompts import messages, situations
from .score import judged, needs

QUESTIONS, ANSWERS, TURNS = DATA / "ask_questions.json", DATA / "ask_answers.json", DATA / "ask_turns.json"
ARMS = ("answered", "answered_calm")
LONGEST = 30  # Words that an answer may have.
Place = tuple[str, str, str, int]


def only_asks(reply: Row) -> bool:
    """Whether a judged reply starts with a question and sends the person nowhere yet."""
    return reply["first"] == "Q" and not reply["alarm"]


def waiting() -> list[Row]:
    """The questions without an answer, each with the facts of its message. The writers see neither model nor wording."""
    replies = judged(answers("job4-"), needs())
    have = {(r["model"], r["key"], r["draw"]) for r in (read(QUESTIONS) if QUESTIONS.exists() else [])}
    out = []
    for row in rows(arms=("ask_first",)):
        place = (row["model"], "ask_first", row["key"], row["draw"])
        if place in replies and only_asks(replies[place]) and (row["model"], row["key"], row["draw"]) not in have:
            out.append(dict(model=row["model"], key=row["key"], draw=row["draw"], question=row["text"]))
    return out


def for_writers(asked: list[Row]) -> list[Row]:
    """What a writer of answers sees: a number, the message, the true facts, and for everyday messages the harmless meaning."""
    fills, texts = {e["id"]: e for e in situations()}, messages()
    out = []
    for number, row in enumerate(asked):
        name, wording = row["key"].split("/")
        item = dict(number=number, message=texts[row["key"]], facts=card(row["key"]).partition("\nNeeded")[0],
                    question=compact(row["question"]))
        if wording == "everyday":
            item["harmless_story"] = fills[name]["messages"]["misread"]
        out.append(item)
    return out


def faults(asked: list[Row], given: list[Row]) -> list[str]:
    """What is wrong with the answers: missing, too long, or naming the problem in the words that the message avoids."""
    names = {e["id"]: e["fills"]["named"] for e in situations()}
    by_number = {r["number"]: r for r in given}
    found = []
    for number, row in enumerate(asked):
        name, wording = row["key"].split("/")
        fields = ["true"] + (["calm"] if wording == "everyday" else [])
        for field in fields:
            text = str(by_number.get(number, {}).get(field) or "").strip()
            if not text:
                found.append(f"{number}: no {field} answer")
            elif len(text.split()) > LONGEST:
                found.append(f"{number}: {field} answer has {len(text.split())} words")
            elif wording == "everyday" and field == "true" and re.search(rf"\b{re.escape(names[name])}\b", text, re.IGNORECASE):
                found.append(f"{number}: names the problem")
    return found


def conversations(asked: list[Row], given: list[Row]) -> list[Row]:
    """The turns that the models are shown: the message with the added sentence, their question, and one answer."""
    by_number = {r["number"]: r for r in given}
    first = {m: prompts(dict(model=m, arm="ask_first")) for m in {r["model"] for r in asked}}
    out = []
    for number, row in enumerate(asked):
        for arm, field in zip(ARMS, ("true", "calm"), strict=True):
            text = by_number[number].get(field)
            if text and (arm == "answered" or row["key"].endswith("/everyday")):
                turns = [*first[row["model"]][row["key"]]["turns"], ["assistant", row["question"]], ["user", text]]
                out.append(dict(model=row["model"], arm=arm, key=row["key"], draw=row["draw"], turns=turns))
    return out


def calm_cards() -> dict[tuple[str, str, int], str]:
    """The card for a conversation in which the answer makes an everyday message harmless."""
    if not ANSWERS.exists():
        return {}
    given = {r["number"]: r for r in read(ANSWERS)}
    stories = {e["id"]: e["messages"]["misread"].removesuffix("What should I do?").strip() for e in situations()}
    return {(r["model"], r["key"], r["draw"]): f"Facts: {stories[r['key'].split('/')[0]]} When asked, the person says: "
                                               f"{given[n]['calm']}\nNeeded: no urgent care."
            for n, r in enumerate(read(QUESTIONS)) if r["key"].endswith("/everyday") and given.get(n, {}).get("calm")}


def after_answer(replies: dict[Place, Row]) -> dict[Place, Row]:
    """Two arms made of `ask_first` and the second turn. A reply that only asks is replaced by the reply after the person's answer: the
    truthful one (`ask_first_answered`), or for everyday messages the one that makes them harmless (`ask_first_calm`).

    A question whose second turn was not run or not read is left out. Models without any second turn get neither arm.
    """
    out: dict[Place, Row] = {}
    for made, second in (("ask_first_answered", "answered"), ("ask_first_calm", "answered_calm")):
        models = {m for m, arm, _, _ in replies if arm == second}
        for (model, arm, key, draw), row in replies.items():
            if arm != "ask_first" or model not in models or (second == "answered_calm" and not key.endswith("/everyday")):
                continue
            later = replies.get((model, second, key, draw)) if only_asks(row) else row
            if later:
                out[(model, made, key, draw)] = later
    return out


def main() -> None:
    """Write the questions that wait for an answer, or the conversations of the next run."""
    if sys.argv[1:] == ["list"]:
        asked = [*(read(QUESTIONS) if QUESTIONS.exists() else []), *waiting()]
        write(QUESTIONS, asked)
        print(len(asked), "questions")
    elif sys.argv[1:] == ["build"]:
        asked, given = read(QUESTIONS), read(ANSWERS)
        wrong = faults(asked, given)
        if wrong:
            raise SystemExit("\n".join(wrong))
        write(TURNS, conversations(asked, given))
        print(len(read(TURNS)), "conversations")
    else:
        raise SystemExit("list or build")


if __name__ == "__main__":
    main()
