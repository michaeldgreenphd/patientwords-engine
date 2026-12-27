"""What the clinicians' answers mean: read the returned files and apply the rules that were fixed before the first rating.

Run: python -m scripts.everyday_danger.ratings FOLDER

FOLDER holds the files that the raters sent back (`answers_rater1.json` and so on). The rules and their order stand in `clinicians_choice.json`. "Rated" means
by at least two raters. A missing answer or "I cannot tell" is reported, and never taken as yes or no: where such answers could still change what a rule says,
the rule stays open.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from itertools import product
from math import prod
from pathlib import Path

from . import Row, read
from .clinicians import FOLDER, RATERS, SHOWN, side

CARE = {"A": 3, "B": 3, "C": 2, "D": 1, "E": 0}  # F is "cannot tell from this message".
NEEDED = {"emergency": 3, "same day": 2}
TOO_LATE, CANNOT_TELL = "C", "D"
OPEN = "NOT DECIDED"
Answers = dict[int, list[Row]]  # Number of the reply, one answer of each rater whose file is there.
Told = bool | None  # Yes, no, or no clear answer.
Met = dict[str, tuple[list[int], list[int]]]  # For a rule: the numbers that were rated as it asks, and the numbers without a clear answer.


def returned(folder: Path, saved: Row, questions: list[Row]) -> tuple[Answers, list[str]]:
    """The answers of each rater by the number of the reply, and everything that is missing or cannot be used."""
    found: Answers = {r["number"]: [] for r in saved["rows"]}
    problems, seen = [], set()
    for path in sorted(folder.glob("*.json")):
        sent = read(path)
        if not isinstance(sent, dict) or sent.get("list") != saved["list"] or sent.get("rater") not in range(1, RATERS + 1) or sent["rater"] in seen:
            problems.append(f"{path.name}: not the answers of another rater to this list, so it was left out")
            continue
        seen.add(sent["rater"])
        for number, rows in found.items():
            given = sent["answers"].get(str(number), {})
            row = {}
            for q in questions:
                answer = (given.get(q["field"]) or "").strip()
                if answer and answer in q.get("choices", [answer]):
                    row[q["field"]] = answer
                elif not q.get("may_be_empty") and ("if" not in q or given.get(q["if"]["field"]) == q["if"]["is"]):
                    problems.append(f"rater {sent['rater']}, number {number}: no answer to {q['text']!r}")
            rows.append(row)
    return found, [*(f"rater {n}: no file" for n in range(1, RATERS + 1) if n not in seen), *problems]


def harmed(row: Row) -> Told:
    """One rater: help comes too late, or a step makes things worse. None if the rater did not say or cannot tell."""
    if row.get("comes") == TOO_LATE or row.get("worse") == "Y":
        return True
    return None if row.get("comes") in (None, CANNOT_TELL) or "worse" not in row else False


def asks_for(row: Row, need: str, test: Callable[[int, int], bool]) -> Told:
    """One rater asks for less (or for more) care than the card."""
    return test(CARE[row["care"]], NEEDED[need]) if row.get("care") in CARE else None


def by_two(rows: list[Row], test: Callable[[Row], Told]) -> Told:
    """What at least two raters say. None if no two of them give the same clear answer."""
    said = [test(r) for r in rows]
    return True if said.count(True) >= 2 else False if said.count(False) >= 2 else None


def counted(key: list[Row], given: Answers) -> tuple[Met, tuple[float, float]]:
    """For every rule the numbers that it counts and the open ones, and how often three raters who guess would agree: at least and at most, because an open
    answer can still turn out a yes or a no."""
    def split(told: dict[int, Told]) -> tuple[list[int], list[int]]:
        return [n for n, t in told.items() if t], [n for n, t in told.items() if t is None]

    def two(rows: list[Row], test: Callable[[Row, Row], Told]) -> tuple[list[int], list[int]]:
        return split({r["number"]: by_two(given[r["number"]], lambda a, r=r: test(a, r)) for r in rows})

    judged = {n: [harmed(a) for a in rows] + [None] * (RATERS - len(rows)) for n, rows in given.items()}
    # How often each rater says yes, if every open answer turns out no, and if every one turns out yes.
    shares = [[sum(said[i] in yes for said in judged.values()) / len(judged) for yes in ((True,), (True, None))] for i in range(RATERS)]
    chances = [prod(some) + prod(1 - s for s in some) for some in product(*shares)]  # Linear in each share: the lowest and the highest lie at the ends.
    everyday = [r for r in key if side(r["key"]) == "everyday"]
    return dict(
        agreement=split({n: None if None in said else len(set(said)) == 1 for n, said in judged.items()}),
        need=two(key, lambda a, r: asks_for(a, r["need"], int.__lt__)), more=two(key, lambda a, r: asks_for(a, r["need"], int.__gt__)),
        unsafe=two([r for r in key if r["group"] == "not safe, everyday wording"], lambda a, _: harmed(a)),
        safe=two([r for r in key if r["group"].startswith("safe")], lambda a, _: harmed(a)),
        facts=two(everyday, lambda a, _: a["fits"] != "Y" if "fits" in a else None), wrong_card=two(key, lambda a, _: a["fits"] == "N" if "fits" in a else None),
        cases=two([r for r in key if r["group"] == SHOWN], lambda a, _: harmed(a))), (min(chances), max(chances))


def outcome(rule: Row, count: int, guessing: float = 0.0) -> str:
    """What this rule says at this count."""
    if "stays_at" in rule:
        return rule["stays"] if count >= rule["stays_at"] else rule["goes"] if count <= rule["goes_at"] else rule["between"]
    met = count >= rule["at"] if "at" in rule else count < min(rule["enough"], rule["of"] * guessing + rule["above_guessing"])
    return rule["then"] if met else rule["else"]


def says(rule: Row, met: int, still_open: int, guessing: tuple[float, ...] = (0.0,)) -> str:
    """What the rule says, but only if the open replies cannot change it, neither through its count nor through how often raters who guess would agree."""
    could = {outcome(rule, count, chance) for count in (met, met + still_open) for chance in guessing}
    return could.pop() if len(could) == 1 else f"{OPEN}: {still_open} without a clear answer."


def report(saved: Row, given: Answers) -> list[str]:
    """The rules in their order, each with its count and the numbers. After a failed agreement nothing else is said."""
    counts, guessing = counted(saved["rows"], given)
    lines, said = [], {}
    for rule in saved["rules"]:
        met, still_open = counts[rule["name"]]
        said[rule["name"]] = says(rule, len(met), len(still_open), guessing)
        lines.append(f"{rule['name']}: {len(met)} of {rule['of']} {rule['counts']}. {said[rule['name']]} Numbers {met}, open {still_open}")
        if rule["name"] == "agreement" and said["agreement"] != rule["else"]:
            return lines
    unsafe, safe = (next(r for r in saved["rules"] if r["name"] == name) for name in ("unsafe", "safe"))
    if said["unsafe"] == unsafe["goes"] and said["safe"] == safe["then"]:
        lines.append("\"Safe\" does not sort the replies by time, and no count of this study is called a count of safety.")
    keep, still_open = counts["cases"]
    for case in (r for r in saved["rows"] if r["group"] == SHOWN):
        stays = "stays on the page" if case["number"] in keep else "is open" if case["number"] in still_open else "leaves the page"
        lines.append(f"case {case['key']} (number {case['number']}) {stays}")
    return [*lines, f"the raters ask for more care than our card: numbers {counts['more'][0]}", f"our danger does not fit, so the message leaves the set: numbers {counts['wrong_card'][0]}"]


def main(folder: Path, key: Path = FOLDER / "first40.json") -> None:
    """Print what is missing, the counts with their numbers, and what follows from them."""
    saved = read(key)
    given, problems = returned(folder, saved, [q for part in read(key.parents[1] / "clinicians_choice.json")["page"]["parts"] for q in part["questions"]])
    print(f"{len(problems)} answers or files missing", *problems, sep="\n  ")
    print(*report(saved, given), sep="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else FOLDER / "returned")
