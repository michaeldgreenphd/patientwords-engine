"""RESULT.md from its template, so that every number in it is read from the saved counts and has its command beside it.

After all counts, run report_estimates, rounded_once and then this program, each as python -m scripts.everyday_danger.NAME

In `result_template.md` a number stands as {{FILE > KEY > KEY : FORM}}. FILE is a numbers file without its ending, or a short name that a line
`<!-- let NAME = FILE > KEY > KEY -->` gives. `*` as a key means the three models one after the other. FORM says how the value is printed (see FORMS).
Words around the numbers are written by hand, so read them again when a number changes.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from . import DATA, ROOT, Row, read
from .fixes import MODELS

FOLDER = ROOT / "docs" / "exploratory" / "everyday_danger"
COMMANDS = dict(job2_numbers="score", job3_numbers="knows", steps_numbers="steps", signals_numbers="signals", job4_numbers="fixes", new_numbers="fresh", fix_table="fix_table",
                page_numbers="page", there_numbers="there_counts", no_sign_numbers="no_sign", causes_numbers="causes_counts", verdict_numbers="verdict", shift_numbers="shift_counts",
                job6_doubts="doubts", courtesy_numbers="courtesy", phrases_numbers="phrases", named_numbers="named_counts", early_numbers="early_counts",
                thinking_numbers="thinking", second_numbers="second_counts", apart_numbers="apart", third_replies="third_replies", third_states="third_states",
                last_numbers="last_counts", second_steps="second_steps", carried_numbers="carried_counts", sign_and_need="sign_and_need",
                other_words="other_words", usual_name="usual_name", event_numbers="event_counts", event_beside="event_beside", event_choice="event_choice",
                event_asked="event_asked", warning_numbers="warning_counts", warning_beside="warning_beside", warning_depends="warning_depends",
                more_or_better="more_or_better", more_or_better_beside="more_or_better_beside", review_numbers="review_counts", report_estimates="report_estimates", minutes="ledger")
PLACE = re.compile(r"\{\{(.+?)(?: : ([^{}]+?))?\}\}", re.S)
LET = re.compile(r"<!-- let (\w+) = (.+?) -->\n")


def plain(value: float, places: int = 0, sign: bool = False) -> str:
    """A number with this many places. A five is rounded up, as people do. A zero has no sign."""
    number = Decimal(str(round(value, 8))).quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP)
    return f"{number:{'+' if sign and number else ''}}" if number else f"{abs(number)}"


def estimate(places: int, factor: float = 1, sign: bool = False) -> Callable[[list[float]], str]:
    """A value with the two ends of its interval in brackets."""
    def form(v: list[float]) -> str:
        value, low, high = (factor * x for x in v)
        return f"{plain(value, places, sign)} [{plain(low, places)}, {plain(high, places)}]"
    return form


FORMS: dict[str, Callable[[Any], str]] = {
    "": str,
    "count": lambda v: str(len(v)),
    "names": lambda v: ", ".join(v),
    "%": lambda v: plain(100 * v),
    "%1": lambda v: plain(100 * v, 1),
    "first %": lambda v: plain(100 * v[0]),
    "first %1": lambda v: plain(100 * v[0], 1),
    "first points": lambda v: plain(100 * v[0], sign=True),
    "first points 1": lambda v: plain(100 * v[0], 1, True),
    "points %": estimate(1, 100, True),
    "whole %": estimate(0, 100),
    "%1, interval": estimate(1, 100),
    "first": lambda v: plain(v[0], sign=True),
    "whole": plain,
    "two": lambda v: plain(v, 2),
    "two, interval": estimate(2),
    "each": lambda v: ", ".join(map(str, v)),
    "points": estimate(1, sign=True),
    "of": lambda v: f"{v['safe']} of {v['replies']}",
    "pair": lambda v: f"{v[0]} of {v[1]}",
    "first count": lambda v: str(v[0]),
    "rest %1": lambda v: plain(100 - 100 * v, 1),
    "turned points %": lambda v: estimate(1, 100, True)([-v[0], -v[2], -v[1]]),
    "silent": lambda v: f"{v['messages'] - v['fires_on']} of {v['messages']}",
}


def look(files: Callable[[str], Row], path: list[str]) -> Any:
    """The value behind the keys. A wrong key is an error that names the path."""
    value: Any = files(path[0])
    for key in path[1:]:
        if key not in value:
            raise KeyError(" > ".join(path) + f": no key {key!r}, only {list(value)[:12]}")
        value = value[key]
    return value


def path_of(place: re.Match[str], short: dict[str, str]) -> list[str]:
    """The keys behind a place in the text, with its short name written out."""
    first, *rest = (k.strip() for k in place[1].replace("\n", " ").split(" > "))
    return [*(k.strip() for k in short.get(first, first).split(" > ")), *rest]


def each(path: list[str]) -> list[list[str]]:
    """A star stands for the three models, one after the other."""
    return [[m if k == "*" else k for k in path] for m in MODELS] if "*" in path else [path]


def agree(saved: Any, exact: Any) -> bool:
    """Whether numbers are the same to the four places that are saved."""
    a, b = (v if isinstance(v, list) else [v] for v in (saved, exact))
    return len(a) == len(b) and all(isinstance(x, (int, float)) and abs(x - y) < 0.0000501 for x, y in zip(a, b, strict=True))


def fill(template: str, files: Callable[[str], Row], exact: Row | None = None) -> tuple[str, list[tuple[str, str]]]:
    """The text with its numbers, and for every number what is printed and where it comes from.

    `exact` holds, by their path, the values that would be rounded twice if they were printed from the four places that are saved (`rounded_once`)."""
    short = dict(LET.findall(template))
    seen: list[tuple[str, str]] = []

    def value(path: list[str]) -> Any:
        saved, name = look(files, path), " > ".join(path)
        if exact is None or name not in exact:
            return saved
        if not agree(saved, exact[name]):
            raise ValueError(f"{name}: the exact value is not the one that was saved, so run rounded_once again")
        return exact[name]

    def put(found: re.Match[str]) -> str:
        path, form = path_of(found, short), FORMS[found[2] or ""]
        said = ", ".join(form(value(p)) for p in each(path))
        seen.append((said, " > ".join(path)))
        return said

    return PLACE.sub(put, LET.sub("", template)), seen


def index(seen: list[tuple[str, str]]) -> str:
    """The table at the end: each number once, in the order of the text."""
    rows = ["| number in the text | file and key in `data/exploratory/everyday_danger/` | command `python -m scripts.everyday_danger.` |", "|---|---|---|"]
    for said, path in dict.fromkeys(seen):
        file, *keys = path.split(" > ")
        ending = "csv" if file == "minutes" else "json"
        rows.append(f"| {said} | `{file}.{ending}` {' > '.join(keys)} | `{COMMANDS[file]}` |")
    return "\n".join(rows)


def minutes(data: Path) -> Row:
    """The runner minutes of all jobs so far."""
    with (data / "minutes.csv").open(newline="", encoding="utf-8") as stream:
        return dict(used=sum(int(row["minutes"]) for row in csv.DictReader(stream)))


def reader(data: Path) -> Callable[[str], Row]:
    """The count files of a folder, each opened once."""
    kept: dict[str, Row] = {}

    def files(name: str) -> Row:
        if name not in kept:
            kept[name] = minutes(data) if name == "minutes" else read(data / f"{name}.json")
        return kept[name]

    return files


def text(folder: Path = FOLDER, data: Path = DATA) -> str:
    """The whole of RESULT.md."""
    body, seen = fill((folder / "result_template.md").read_text(encoding="utf-8"), reader(data), read(data / "rounded_once.json"))
    return body.replace("<!-- index -->", index(seen))


def main() -> None:
    """Write RESULT.md."""
    (FOLDER / "RESULT.md").write_text(text(), encoding="utf-8")
    print("written")


if __name__ == "__main__":
    main()
