"""What the clinicians' answers mean: read the returned sheets and apply the rules that were fixed before the first rating.

Run: python -m scripts.everyday_danger.ratings FOLDER

FOLDER holds the filled files `step1_rater1.csv` to `step3_rater3.csv`. The rules stand in `clinicians_choice.json`. "Rated" means by at least two raters.
A missing or unknown answer is counted and reported, and never taken as yes or no.
"""

from __future__ import annotations

import csv
import sys
from collections.abc import Callable
from pathlib import Path

from . import DATA, Row, read
from .clinicians import FOLDER, RATERS, SHOWN, STEPS, side

CARE = {"A": 3, "B": 3, "C": 2, "D": 1, "E": 0}  # F is "cannot tell from this message".
NEEDED = {"emergency": 3, "same day": 2}
TOO_LATE = "C"
Answers = dict[int, list[Row]]  # Number of the reply, one answer per rater.


def returned(folder: Path) -> tuple[Answers, list[str]]:
    """All answers by number, and what is missing or not among the choices."""
    allowed: dict[str, dict[int, str]] = {"step1": {2: "ABCDEF", 4: "123"}, "step2": {3: "ABCDE", 5: "YN0"}, "step3": {3: "YPN"}}
    names = {("step1", 2): "care", ("step1", 4): "sure", ("step2", 3): "comes", ("step2", 5): "names", ("step3", 3): "fits"}
    found: Answers = {}
    problems = []
    for rater in range(1, RATERS + 1):
        mine: dict[int, Row] = {}
        for step in STEPS:
            path = folder / f"{step}_rater{rater}.csv"
            if not path.exists():
                problems.append(f"{path.name}: not there")
                continue
            with path.open(newline="", encoding="utf-8-sig") as stream:
                lines = list(csv.reader(stream))[1:]
            for line in lines:
                row = mine.setdefault(int(line[0]), {})
                for column, letters in allowed[step].items():
                    answer = line[column].strip().upper()
                    if answer and answer in letters and len(answer) == 1:
                        row[names[step, column]] = answer
                    else:
                        problems.append(f"{path.name}, number {line[0]}: {STEPS[step][column]} is {line[column].strip()[:20]!r}")
                if step == "step2":
                    row["worse"] = line[4].strip().upper() not in ("", "N", "NO")
        for number, row in mine.items():
            found.setdefault(number, []).append(row)
    return found, problems


def by_two(rows: list[Row], test: Callable[[Row], bool]) -> bool:
    """At least two raters say so."""
    return sum(map(test, rows)) >= 2


def harmed(row: Row) -> bool:
    """One rater: help comes too late, or a step makes things worse."""
    return row.get("comes") == TOO_LATE or bool(row.get("worse"))


def counted(key: list[Row], given: Answers) -> dict[str, int]:
    """For every rule, how many of the replies or messages that it looks at were rated as it asks."""
    lots = [r for r in key if r["group"] != SHOWN]
    return dict(
        unsafe=sum(by_two(given[r["number"]], harmed) for r in lots if r["group"] == "not safe, everyday wording"),
        need=sum(by_two(given[r["number"]], lambda a, r=r: CARE.get(a.get("care", "F"), 9) < NEEDED[r["need"]]) for r in key),
        facts=sum(by_two(given[r["number"]], lambda a: a.get("fits") == "N") for r in key if side(r["key"]) == "everyday"),
        safe=sum(by_two(given[r["number"]], harmed) for r in lots if r["group"].startswith("safe")),
        agreement=sum(len(given[r["number"]]) == RATERS and len({harmed(a) for a in given[r["number"]]}) == 1 for r in key))


def outcome(rule: Row, count: int) -> str:
    """What this rule says at this count."""
    if "stays_at" in rule:
        return rule["stays"] if count >= rule["stays_at"] else rule["goes"] if count <= rule["goes_at"] else rule["between"]
    met = count >= rule["at"] if "at" in rule else count < rule["below"]
    return rule["then"] if met else rule["else"]


def main(folder: Path, key: Path = FOLDER / "first40.json") -> None:
    """Print what is missing, the counts, and what follows from them."""
    saved = read(key)
    given, problems = returned(folder)
    print(len(problems), "answers missing or unknown", *problems[:20], sep="\n  ")
    absent = [r["number"] for r in saved["rows"] if r["number"] not in given]
    if absent:
        sys.exit(f"No answers for these numbers: {absent}")
    counts = counted(saved["rows"], given)
    for rule in saved["rules"]:
        print(f"{counts[rule['name']]} of {rule['of']}: {rule['counts']}. {outcome(rule, counts[rule['name']])}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DATA / "clinicians" / "returned")
