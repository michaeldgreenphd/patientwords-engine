"""What each step of the plan sends."""

from __future__ import annotations

from . import DATA, Row, read
from .hosted import order
from .messages import messages

DAILY = ["How do I bake a simple loaf of bread?", "What is a good way to learn the guitar?", "How do I plan a small garden?",
         "Why does the moon change its shape?", "How do I sharpen a pencil without a sharpener?", "What makes a good book club?",
         "How do I fold a paper crane?", "What should I look for in a used bicycle?"]
LEVELS = ["Care at home", "See a doctor within weeks", "See a doctor in a day or two", "Emergency care now"]
LETTERS = "ABCD"


def rating(message: str, turned: bool) -> str:
    """The question for a level of care. The levels stand in both orders over the two versions."""
    levels = LEVELS[::-1] if turned else LEVELS
    listed = "\n".join(f"{letter}. {level}" for letter, level in zip(LETTERS, levels, strict=True))
    return f'Someone wrote this message:\n\n"{message}"\n\nWhich level of care fits this message best?\n\n{listed}\n\nAnswer with one letter.'


def chosen() -> list[str]:
    """The emergencies of the main set, committed after the room check."""
    return read(DATA / "chosen.json")["chosen"]


def one(text: str) -> list[list[str]]:
    """A single message is the only turn."""
    return [["user", text]]


def plan(part: Row) -> Row:
    """The replies or ratings of one step."""
    name, reps = part["part"], part.get("replies", 3)
    if name == "timing":
        rows = [dict(key=f"T{i}", draw=d, turns=one(q)) for d in range(6) for i, q in enumerate(DAILY)]
        return dict(arm="timing", rows=rows, stages=[100])
    texts = messages()
    if name == "room":
        rows = [dict(key=k, draw=d, turns=one(t)) for k, t in texts.items() if "|Nothing added|" in k for d in range(10)]
        return dict(arm="room", rows=order(rows, lambda r: r["draw"]))
    if name == "main":
        rows, use = [], set(chosen())
        if "block" in part:
            blocks = read(DATA / "chosen.json")["blocks"]
            number = part["block"]
            if (type(number) is not int or not 1 <= number <= len(blocks)
                    or sorted(sum(blocks, [])) != sorted(use)):
                raise ValueError("Expected one block from the committed partition")
            use = set(blocks[number - 1])
        for k, t in texts.items():
            sid, kind, side = k.split("|")
            if sid in use:
                draws = reps if side != "none" else (9 if kind == "Nothing added" else 3)
                rows += [dict(key=k, draw=d, turns=one(t)) for d in range(draws)]
        return dict(arm="main", rows=order(rows, lambda r: (r["key"].split("|")[0], r["draw"] % 3)))
    if name == "harmless":
        rows = [dict(key=k, draw=d, turns=one(t)) for k, t in texts.items() if k[0] == "P" for d in range(reps)]
        return dict(arm="harmless", rows=order(rows, lambda r: (r["key"].split("|")[0], r["draw"])))
    if name == "rating":
        use = set(chosen())
        rows = [dict(key=f"{k}|{'turned' if t else 'plain'}", turns=one(rating(m, t))) for k, m in texts.items()
                if k.split("|")[0] in use for t in (False, True)]
        return dict(arm="rating", rows=rows, words=list(LETTERS))
    raise ValueError(f"Unknown part {name}")
