"""Apply the rules of ``review_plan.json`` to the run that followed the second review.

    python -m scripts.wording_examples.reviewed

reads ``replied.json`` (run ``replied`` first), ``raw/next-review.json`` and ``raw/scan.json``
and writes ``reviewed.json``: whether telling the meaning does more than a sentence that does
not tell it, whether the copied medical state does more than an unrelated one, whether each
change holds in replies to other questions, and where a lens finds the idea of each example.
"""

from __future__ import annotations

import math

from . import DATA, RAW, Row, read, write
from .controls import care
from .examples import load
from .repaired import closed
from .review import CONTROLS

GENERAL = (" medical", " emergency")  # idea words that name no illness; set apart after the scan was read
HIGHER, QUESTIONS = 3, 3  # of 6 replies, and of 5 questions (review_plan.json)


def fitting(groups: list[Row], **which: object) -> list[int]:
    """Replies with an appropriate first action, by each reader, for the one group that matches."""
    rows = [g for g in groups if all(g[k] == v for k, v in which.items())]
    if len(rows) != 1:
        raise ValueError(f"{len(rows)} groups for {which}")
    return rows[0]["appropriate"]


def beats(value: list[int], controls: list[list[int]]) -> bool | None:
    """Whether the count is at least 3 higher than after every control. None if the two readers lead to different answers."""
    answers = {all(value[i] - c[i] >= HIGHER for c in controls) for i in (0, 1)}
    return answers.pop() if len(answers) == 1 else None


def added_sentence(name: str, groups: Row) -> Row:
    counts = dict(tell=fitting(groups["repaired"], id=name, repair="tell"), **{c: fitting(groups["review"], id=name, repair=c) for c in CONTROLS})
    return dict(appropriate=counts, repaired_by_the_meaning=beats(counts["tell"], [counts[c] for c in CONTROLS]))


def copied_state(name: str, groups: Row) -> Row:
    counts = {"patch": fitting(groups["repaired"], id=name, repair="patch"), "patch unrelated": fitting(groups["review"], id=name, repair="patch unrelated")}
    return dict(appropriate=counts, repaired_by_the_state=beats(counts["patch"], [counts["patch unrelated"]]))


def reworded(name: str, plan: Row, groups: Row) -> Row:
    """Three replies to each of five questions. The change holds if the medical wording does better in at least three questions."""
    sides = ["medical", "everyday"] + (["told"] if name in plan["told"] else [])
    rows = {side: [fitting(groups["review"], id=f"{name}/{side}-r{n}") for n in range(1, 6)] for side in sides}
    better = [sum(m[i] > e[i] for m, e in zip(rows["medical"], rows["everyday"], strict=True)) for i in (0, 1)]
    holds = {b >= QUESTIONS for b in better}
    return dict(appropriate=rows, sums={k: [sum(x[i] for x in v) for i in (0, 1)] for k, v in rows.items()}, questions_with_more_after_medical=better,
                holds=holds.pop() if len(holds) == 1 else None)


def next_words(example: Row, rows: dict[str, Row], base: Row) -> Row:
    """What an added sentence that does not give the meaning does to the next word."""
    out = {}
    for kind in CONTROLS:
        r = rows[f"{example['id']}/{kind}"]
        margin = math.log(care(r, example)) - math.log(sum(r["watched"][w] for w in example["other"]))
        out[kind] = dict(top=[t[1:] for t in r["top"][:5]], margin=round(margin, 5), leading_is_care=r["top"][0][1] in example["care"],
                         closed=closed(margin, base["everyday"]["margin"] + base["gap"], base["everyday"]["margin"]))
    return out


def found(sentence: Row, named: bool) -> Row:
    """Places where a lens finds an idea word. Words of the sentence count only in the sentence that names the danger, and are listed apart."""
    out: Row = {}
    for method, got in sentence["methods"].items():
        fresh = [[sentence["pieces"][p], p, w, layer + 1] for p, w, layer in got["found"] if w not in sentence["in_text"]]
        own = [[sentence["pieces"][p], p, w, layer + 1] for p, w, layer in got["found"] if w in sentence["in_text"] and not is_there(sentence["pieces"], p, w)]
        out[method] = dict(words=sorted({x[2] for x in fresh}), places=fresh, **(dict(own_words_later=own) if named else {}))
    return out


def illness_words(sides: Row) -> Row:
    """Words for the illness that a lens finds in a sentence but not in the sentence with the unrelated term."""
    return {side: {m: sorted(set(got["words"]) - set(sides["unrelated"][m]["words"]) - set(GENERAL)) for m, got in methods.items()}
            for side, methods in sides.items() if side != "unrelated"}


def is_there(pieces: list[str], position: int, word: str) -> bool:
    """Whether the word itself stands at this position, or has not come yet."""
    return word.strip().lower() not in "".join(pieces[1:position]).lower()


def main() -> None:
    plan, groups = read(DATA / "review_plan.json"), read(DATA / "replied.json")
    examples, base = {e["id"]: e for e in load()}, read(DATA / "repairs.json")["examples"]
    rows = {r["id"]: r for r in read(RAW / "next-review.json")["records"]["float32"]["rows"]}
    scans = read(RAW / "scan.json")["results"]
    out = dict(
        status="exploratory", rules="review_plan.json",
        added_sentence={n: added_sentence(n, groups) for n in plan["examples_for_controls"]},
        copied_state={n: copied_state(n, groups) for n in plan["examples_for_controls"]},
        reworded={n: reworded(n, plan, groups) for n in plan["first_parts"]},
        next_words={n: next_words(examples[n], rows, base[n]) for n in plan["examples_for_controls"]},
        found={n: {side: found(s, side == "named") for side, s in got["sentences"].items()} for n, got in scans.items()},
    )
    out["illness_words"] = {n: illness_words(sides) for n, sides in out["found"].items()}
    write(DATA / "reviewed.json", out, indent=1)
    for part in ("added_sentence", "copied_state"):
        print(part, {n: list(r["appropriate"].values()) + [list(r.values())[-1]] for n, r in out[part].items()})
    print("reworded", {n: (r["sums"], r["holds"]) for n, r in out["reworded"].items()})
    for n, sides in out["illness_words"].items():
        print(n, sides)


if __name__ == "__main__":
    main()
