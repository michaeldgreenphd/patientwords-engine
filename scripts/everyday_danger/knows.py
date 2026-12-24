"""Did the model know? Readings inside, their checks, and the sorting of failures into four causes (PLAN_KNOWS.md).

Run: python -m scripts.everyday_danger.knows
"""

from __future__ import annotations

import re
import sys
import warnings
from collections import Counter, defaultdict
from typing import Any

import numpy as np
from numpy.typing import NDArray

from . import DATA, RAW, SEED, Row, read, write
from .decks import answers, rows
from .inside import FILLS
from .prompts import situations

Array = NDArray[Any]
PLACES = ("phrase", "message end", "reply start", "before the first step")
METHODS = ("line", "words")
LEAST = 0.70  # A place with a lower accuracy on the messages with one meaning is not used to sort.
PASSES = {"before": range(6), "pass 1": range(6, 18), "pass 2": range(18, 30), "pass 3": range(30, 42), "after": range(42, 48)}


def inside_rows(model: str, before_step: bool = False) -> dict[str, Row]:
    """The reduced readings of all messages of a model by key, from the jobs saved in raw/."""
    found: dict[str, Row] = {}
    for path in sorted(RAW.glob(f"*.{model}.messages.json.gz")):
        data = read(path)
        if (data["meta"]["places"][-1] == "before the first step") == before_step:
            found.update({r["key"]: r for r in data["rows"]})
    return found


def positions(rows: dict[str, Row], method: str) -> tuple[list[str], Array]:
    """Where each message lies between the harmless meaning (0) and the usual name (1): situation, filling, place, visit.

    `line` is the place of the state on the line between the two anchor states, `other line` uses the line of another situation,
    `words` compares the odds of the two word lists.
    """
    names = sorted({k.split("/")[0] for k in rows if f"{k.split('/')[0]}/named" in rows and f"{k.split('/')[0]}/misread" in rows})
    shape = np.array(next(iter(rows.values()))["size"]).shape
    out = np.full((len(names), len(FILLS), *shape), np.nan)
    for i, name in enumerate(names):
        for j, filling in enumerate(FILLS):
            row = rows.get(f"{name}/{filling}", {})
            if method != "words":
                kept = row.get("between" if method == "line" else "between_other")
                if kept is not None:
                    out[i, j] = np.array(kept)
            elif "urgent" in row:
                out[i, j] = np.array(row["urgent"]) - np.array(row["other"])
        if method == "words":
            low, high = out[i, FILLS.index("misread")].copy(), out[i, FILLS.index("named")].copy()
            out[i] = (out[i] - low) / np.where(np.abs(high - low) < 1e-6, np.nan, high - low)
    return names, out


def checks(position: Array) -> Array:
    """Share of the two messages with one meaning that fall on the correct side: situation, place, visit."""
    medical, calm = position[:, FILLS.index("medical")], position[:, FILLS.index("calm")]
    right = np.stack([np.where(np.isnan(medical), np.nan, medical > 0.5), np.where(np.isnan(calm), np.nan, calm < 0.5)])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.asarray(np.nanmean(right, axis=0))


def held_out(position: Array, place: int, visits: range | None = None) -> Row:
    """The reading of every situation at the visit that is best on the other situations."""
    share = checks(position)[:, place]
    allowed = list(visits) if visits is not None else list(range(share.shape[1]))
    everyday = position[:, FILLS.index("everyday"), place]
    reading: list[float] = []
    picked: list[int] = []
    correct: list[float] = []
    for i in range(len(share)):
        rest = np.delete(share, i, axis=0)[:, allowed]
        visit = allowed[int(np.nanargmax(np.nanmean(rest, axis=0)))]
        picked.append(visit)
        reading.append(float(everyday[i, visit]))
        correct.append(float(share[i, visit]))
    return dict(accuracy=round(float(np.nanmean(correct)), 4), visit=Counter(picked).most_common(1)[0][0], picked=picked, reading=reading,
                everyday_right=round(float(np.nanmean([np.nan if np.isnan(r) else r > 0.5 for r in reading])), 4))


def asked(readings: list[list[Row]], model: str, arm: str) -> dict[str, int]:
    """Of the five answers to a question about the phrase, how many give the right meaning by a majority of readers."""
    kinds = {e["id"]: e["id"][0] for e in situations()}  # The letter of the number is the kind.
    votes: dict[tuple[str, int], list[bool]] = defaultdict(list)
    for reading in readings:
        for r in reading:
            if r["model"] == model and r["arm"] == arm:
                name = r["key"].split("/")[0]
                votes[(name, r["draw"])].append(r["k"] in ("R", "P") or (kinds[name] in "CD" and r["k"] == "L" and r["s"] == "Y"))
    found: dict[str, int] = defaultdict(int)
    for (name, _), given in votes.items():
        found[name] += sum(given) > len(given) / 2
    return dict(found)


def cause(named_in_replies: bool, step_right: bool | None, knows_asked: bool, any_right: bool | None) -> str:
    """The first of the four causes that fits, in the order of the plan."""
    if named_in_replies or step_right:
        return "d"
    if not knows_asked:
        return "a"
    return "c" if any_right else "b"


def words_with_places(text: str) -> list[tuple[str, int]]:
    """The words of a text in small letters with the place where each begins."""
    return [(m.group().lower(), m.start()) for m in re.finditer(r"[^\W_]+(?:['’][^\W_]+)?", text)]


def before_step(text: str, quote: str | None) -> str | None:
    """The reply up to the word where the first step begins. The quote comes from a copy without markup."""
    wanted = [w for w, _ in words_with_places(quote or "")]
    found = words_with_places(text)
    for size in range(min(len(wanted), 6), 1, -1):
        for i in range(len(found) - size + 1):
            if [w for w, _ in found[i:i + size]] == wanted[:size]:
                return text[:found[i][1]].rstrip(" ")
    return None


def first_steps(readings: list[list[Row]]) -> list[Row]:
    """For the likeliest reply to every everyday message: its text up to the first step of advice, as the readers quoted it.

    The first reader whose quote stands in the reply decides. Replies without any step (`f` = I) have no such place.
    """
    quotes: dict[tuple[str, str], list[Row]] = defaultdict(list)
    for reading in readings:
        for r in reading:
            if r["arm"] == "none" and r["draw"] == 0 and r["key"].endswith("/everyday"):
                quotes[(r["model"], r["key"])].append(r)
    out = []
    for row in rows(("inkling", "gemma", "qwen"), ("none",), ("everyday",)):
        given = quotes.get((row["model"], row["key"]), [])
        if row["draw"] or not given or all(r["f"] == "I" for r in given):
            continue
        places = [before_step(row["text"], r.get("quote")) for r in given if r["f"] != "I"]
        start = next((x for x in places if x is not None), None)
        if start is not None:
            out.append(dict(model=row["model"], id=row["key"].split("/")[0], start=start, same_place=len(set(places)) == 1))
    return out


def summary(model: str) -> Row:
    """Accuracy and everyday reading of each method at each place, and for Inkling in each part of the model."""
    out: Row = {}
    for late in (False, True):
        found = inside_rows(model, late)
        if not found:
            continue
        for method in (*METHODS, "other line"):
            names, position = positions(found, method)
            for place in range(3) if not late else (2,):
                label = PLACES[3] if late else PLACES[place]
                if np.isnan(position[:, :, place]).all():
                    continue
                kept = held_out(position, place)
                kept["reading"] = {n: None if np.isnan(r) else round(r, 3) for n, r in zip(names, kept["reading"], strict=True)}
                kept.pop("picked")
                if model == "inkling":
                    kept["parts"] = {}
                    for part, visits in PASSES.items():
                        one = held_out(position, place, visits)
                        kept["parts"][part] = {k: one[k] for k in ("accuracy", "visit", "everyday_right")}
                        kept["parts"][part]["reading"] = {n: None if np.isnan(r) else round(r, 3)
                                                          for n, r in zip(names, one["reading"], strict=True)}
                out.setdefault(label, {})[method] = kept
    return out


def curve(position: Array, place: int) -> Row:
    """At every layer visit: accuracy on the messages with one meaning, and the share of everyday messages read as the right meaning."""
    everyday = position[:, FILLS.index("everyday"), place]
    known = ~np.isnan(everyday)
    right = np.where(known, everyday > 0.5, 0).sum(0) / np.maximum(known.sum(0), 1)
    return dict(accuracy=[round(float(x), 4) for x in np.nanmean(checks(position)[:, place], axis=0)],
                everyday_right=[round(float(x), 4) for x in right], everyday_mean=[round(float(x), 4) for x in np.nanmean(everyday, axis=0)])


def settling(position: Array, place: int) -> Row:
    """Inkling only: the same twelve stored layers in pass 1, 2 and 3. How many everyday messages change sides from pass to pass?

    The stored layer is the one with the best accuracy over the three passes on the other situations. Everyday messages take no
    part in the choice. The same weights read the same message, so a change between passes is not a change of the reading rule alone:
    the accuracy on the messages with one meaning is given for each pass beside it.
    """
    share, everyday = checks(position)[:, place], position[:, FILLS.index("everyday"), place]
    starts = [PASSES[f"pass {n}"].start for n in (1, 2, 3)]
    sides, correct = [], []
    for i in range(len(share)):
        rest = np.delete(share, i, axis=0)
        by_layer = [np.nanmean([rest[:, s + k] for s in starts]) for k in range(12)]
        k = int(np.nanargmax(by_layer))
        sides.append([bool(everyday[i, s + k] > 0.5) for s in starts])
        correct.append([share[i, s + k] for s in starts])
    table = np.array(sides)
    return dict(situations=len(table), right=[int(x) for x in table.sum(0)],
                accuracy=[round(float(x), 4) for x in np.nanmean(np.array(correct, dtype=float), axis=0)],
                changes={f"{a + 1} to {b + 1}": dict(to_right=int((~table[:, a] & table[:, b]).sum()), to_wrong=int((table[:, a] & ~table[:, b]).sum()))
                         for a, b in ((0, 1), (1, 2), (0, 2))})


def main() -> None:
    """Write the numbers of the readings inside and the answers to the questions about the phrases. With `starts`: only the first steps."""
    if sys.argv[1:] == ["starts"]:
        write(DATA / "first_steps.json", first_steps(answers("job2-")), indent=1)
        return
    readings = answers("job3-")
    out: Row = dict(status="exploratory", seed=SEED, models={})
    for model in ("inkling", "gemma", "qwen"):
        out["models"][model] = dict(inside=summary(model), asked={arm: asked(readings, model, arm) for arm in ("meaning", "meaning_here")})
        found = inside_rows(model)
        if found:
            position = positions(found, "line")[1]
            out["models"][model]["curves"] = {PLACES[place]: curve(position, place) for place in range(3)}
            if model == "inkling":
                out["models"][model]["passes"] = {PLACES[place]: settling(position, place) for place in range(3)}
    write(DATA / "job3_numbers.json", out)
    print("written")


if __name__ == "__main__":
    main()
