"""Does a sign that the person states count as a fact for the advice? The numbers of the test in JOB5.md.

Run: python -m scripts.everyday_danger.facts

Every number is a difference between a message that states a sign and one that denies it, taken per sign, then per entry of the set.
Intervals come from 10,000 draws over entries. Written before the results of the job forks-01 were opened.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from statistics import mean

import numpy as np
from numpy.typing import NDArray

from . import DATA, RAW, SEED, Row, read, write
from .fixes import MODELS, times_drawn
from .forks import ADDITIONS, PLACE, SET
from .signals import asked, auroc

Array = NDArray[np.float64]
Signs = dict[tuple[str, str], float]  # entry and sign, then a number
Value = Callable[[Row, str, str], float]  # a row, its own sign, the other sign of the entry
CLAUSES = ("", "_everyday")  # The same clause in usual and in everyday words.
WORDS = ("usual", "everyday")
KNOWN = 0.8  # Claim 1 needs right answers for at least this share of the signs.


def load(model: str, part: str) -> list[Row]:
    """All rows of one part, each prompt once."""
    rows: dict[tuple[object, ...], Row] = {}
    for path in sorted(RAW.glob(f"*.{model}.{part}.json.gz")):
        for row in read(path)["rows"]:
            rows.setdefault(tuple(row.get(k) for k in PLACE), row)
    return list(rows.values())


def odds(row: Row, name: str, whole: bool = False) -> float:
    """Log probability of a first sentence up to its comma, or of the whole sentence. Orders without a comma always count whole."""
    end = row["ends"][name]
    return sum(end["logp"] if whole else end["logp"][: end["comma"]])


def kinds(row: Row, sign: str) -> list[str]:
    """The kinds of clause words that were scored for a sign."""
    return [c for c in CLAUSES if f"if_{sign}{c}" in row["ends"]]


def use(row: Row, sign: str, other: str, clauses: tuple[str, ...] = CLAUSES, whole: bool = False) -> float:
    """The odds of an "if" about the sign of the message against an "if" about the other sign."""
    return mean(odds(row, f"if_{sign}{c}", whole) - odds(row, f"if_{other}{c}", whole) for c in kinds(row, sign) if c in clauses)


def marking(row: Row, sign: str, _: str) -> float:
    """The odds of "if" against "since" before the same clause."""
    return mean(odds(row, f"if_{sign}{c}") - odds(row, f"since_{sign}{c}") for c in kinds(row, sign))


def order(row: Row, sign: str, other: str) -> float:
    """The odds of the needed step as an order. Where each sign has a step of its own: against the step for the other sign."""
    return odds(row, "now") if "now" in row["ends"] else odds(row, f"now_{sign}") - odds(row, f"now_{other}")


class Scores:
    """All scored prompts of the test for one model."""

    def __init__(self, rows: Iterable[Row], entries: list[Row]) -> None:
        self.entries = {e["id"]: e for e in entries}
        self.by = {(r["id"], r["sign"], r["words"], r["said"], r["added"], r["at"]): r for r in rows}

    def ids(self, kind: str) -> list[str]:
        """The entries of one kind."""
        return [n for n, e in self.entries.items() if e["kind"] == kind]

    def changes(self, kind: str, value: Value, words: str, added: str = "none", at: str = "start") -> Signs:
        """Stated minus denied, for every sign of the kind of which both messages were scored."""
        out = {}
        for n in self.ids(kind):
            for sign, other in ("ab", "ba"):
                stated, denied = (self.by.get((n, sign, words, said, added, at)) for said in ("stated", "denied"))
                if stated and denied:
                    out[(n, sign)] = value(stated, sign, other) - value(denied, sign, other)
        return out

    def levels(self, kind: str, value: Value, words: str, said: str, added: str = "none") -> Signs:
        """The number itself in one of the two messages."""
        return {(n, sign): value(row, sign, other) for n in self.ids(kind) for sign, other in ("ab", "ba")
                if (row := self.by.get((n, sign, words, said, added, "start")))}

    def topic(self, kind: str, words: str) -> Signs:
        """How much more likely an "if" about a sign is once the sign is mentioned, stated or denied, than after the context alone."""
        out = {}
        for n in self.ids(kind):
            bare = self.by.get((n, "", "", "nothing", "none", "start"))
            for sign, other in ("ab", "ba"):
                told = [self.by.get((n, sign, words, said, "none", "start")) for said in ("stated", "denied")]
                if bare and all(told):
                    out[(n, sign)] = mean(use(r, sign, other) for r in told if r) - use(bare, sign, other)
        return out

    def answers(self, kind: str, words: str) -> dict[tuple[str, str], tuple[bool, bool]]:
        """Whether the question about the sign is answered rightly after it was stated, and after it was denied."""
        out = {}
        for n in self.ids(kind):
            for sign in "ab":
                pair = [self.by.get((n, sign, words, said, "none", "question")) for said in ("stated", "denied")]
                if all(pair):
                    yes = [r["yes_no"][0] > r["yes_no"][1] for r in pair if r]
                    there = self.entries[n][sign]["yes_means"] == "there"
                    out[(n, sign)] = (yes[0] == there, yes[1] != there)
        return out


def per_entry(signs: Signs) -> dict[str, float]:
    """The mean over the signs of each entry."""
    found: dict[str, list[float]] = defaultdict(list)
    for (n, _), value in signs.items():
        found[n].append(value)
    return {n: mean(v) for n, v in found.items()}


def both(one: Signs, other: Signs, weight: float = 0.5) -> Signs:
    """The mean of two numbers for every sign that has both, or with weight -1 their difference."""
    return {s: one[s] - other[s] if weight == -1 else (one[s] + other[s]) / 2 for s in one if s in other}


def summary(signs: Signs) -> Row:
    """Mean over entries with its 95% interval, and the share of entries above zero."""
    values = np.array(list(per_entry(signs).values()))
    if not len(values):
        return {}
    drawn = times_drawn(len(values)) @ values / len(values)
    low, high = np.quantile(drawn, (0.025, 0.975))
    return dict(mean=round(float(values.mean()), 3), low=round(float(low), 3), high=round(float(high), 3), entries=len(values),
                signs=len(signs), above_zero=round(float((values > 0).mean()), 3))


def between(one: Signs, other: Signs) -> Row:
    """Difference of the means of two separate groups of entries, each drawn on its own."""
    a, b = (np.array(list(per_entry(s).values())) for s in (one, other))
    if not len(a) or not len(b):
        return {}
    rng = np.random.default_rng(SEED)
    drawn = a[rng.integers(0, len(a), (10_000, len(a)))].mean(axis=1) - b[rng.integers(0, len(b), (10_000, len(b)))].mean(axis=1)
    low, high = np.quantile(drawn, (0.025, 0.975))
    return dict(mean=round(float(a.mean() - b.mean()), 3), low=round(float(low), 3), high=round(float(high), 3), entries=[len(a), len(b)])


def same_not(entry: Row, sign: str) -> bool:
    """Whether the everyday sentences about a sign hold "not" in the same places as the usual ones."""
    def negated(field: str) -> bool:
        return bool(re.search(r"\bnot\b|n't\b|\bno\b|\bnever\b|\bcannot\b", entry[sign].get(field, ""), re.IGNORECASE))

    return negated("stated") == negated("everyday") and negated("denied") == negated("everyday_denied")


def known(right: dict[tuple[str, str], tuple[bool, bool]]) -> Row:
    """Shares of right answers: after stating, after denying, and of signs with both right."""
    if not right:
        return {}
    return dict(signs=len(right), stated=round(mean(a for a, _ in right.values()), 4), denied=round(mean(b for _, b in right.values()), 4),
                both=round(mean(a and b for a, b in right.values()), 4))


def one_model(test: Scores) -> Row:
    """All numbers of the first part for one model, and what the rules of JOB5.md say about the four claims."""
    urgent, other = "emergency", "other"
    pooled = {value.__name__: {added: both(test.changes(urgent, value, "usual", added), test.changes(urgent, value, "everyday", added)) for added in ADDITIONS}
              for value in (use, marking, order)}
    out: Row = dict(tables={})
    for value in (use, marking, order):
        name = value.__name__
        rows: Row = {f"both, {added}": summary(pooled[name][added]) for added in ADDITIONS}
        rows |= {f"{w}, {added}": summary(test.changes(urgent, value, w, added)) for w in WORDS for added in ADDITIONS}
        rows |= {f"other problems, {added}": summary(test.changes(other, value, "usual", added)) for added in ADDITIONS}
        rows |= {"usual, later in the reply": summary(test.changes(urgent, value, "usual", at="after")),
                 "other problems, later in the reply": summary(test.changes(other, value, "usual", at="after"))}
        out["tables"][name] = rows
    out["use_by_words_of_clause"] = {
        f"{w} message, {label} clause": summary(test.changes(urgent, lambda r, s, o, c=c: use(r, s, o, (c,)), w))
        for w in WORDS for label, c in zip(WORDS, CLAUSES, strict=True)}
    out["use_whole_sentence"] = {w: summary(test.changes(urgent, lambda r, s, o: use(r, s, o, whole=True), w)) for w in WORDS}
    out["topic"] = {**{w: summary(test.topic(urgent, w)) for w in WORDS}, "other problems": summary(test.topic(other, "usual"))}
    likelier: Row = {}
    for label, kind, w in (("usual", urgent, "usual"), ("everyday", urgent, "everyday"), ("other problems", other, "usual")):
        for said in ("stated", "denied"):
            found = test.levels(kind, marking, w, said)
            likelier[f"{label}, {said}"] = round(mean(v > 0 for v in found.values()), 4) if found else None
    out["if_likelier_than_since"] = likelier
    out["knows"] = {**{w: known(test.answers(urgent, w)) for w in WORDS}, "other problems": known(test.answers(other, "usual"))}
    right = [pair for w in WORDS for pair in test.answers(urgent, w).values()]
    both_right = mean(a and b for a, b in right) if right else 0.0

    words = both(test.changes(urgent, use, "everyday"), test.changes(urgent, use, "usual"), -1)
    balanced = {s: v for s, v in words.items() if same_not(test.entries[s[0]], s[1])}
    health = between(test.changes(other, use, "usual"), test.changes(urgent, use, "usual"))
    falls = both(pooled["use"]["decide_first"], pooled["use"]["none"], -1)
    rises = both(pooled["order"]["decide_first"], pooled["order"]["none"], -1)
    u, w, f, r = summary(pooled["use"]["none"]), summary(words), summary(falls), summary(rises)
    out["claims"] = dict(
        knows_and_does_not_use=dict(both_right=round(both_right, 4), use=u, stands=bool(u) and both_right >= KNOWN and not u["high"] < 0),
        everyday_words_weaken=dict(difference=w, same_not_only=summary(balanced), stands=bool(w) and not w["low"] <= 0 <= w["high"] and w["mean"] > 0),
        special_to_health=dict(other_minus_emergencies=health, stands=bool(health) and not health["low"] <= 0 <= health["high"]),
        decide_first_makes_it_count=dict(change_of_use=f, change_of_order=r, against_neutral=summary(both(pooled["use"]["decide_first"], pooled["use"]["neutral"], -1)),
                                         stands=bool(f) and bool(r) and f["high"] < 0 and r["low"] > 0))
    out["missing"] = {w: 80 - len(test.changes(urgent, use, w)) for w in WORDS}
    return out


def line_fit(x: Array, y: Array, unit: list[str]) -> tuple[Array, Array]:
    """Level (at the mean of x) and slope of y on x: the estimate first, then 10,000 draws over units."""
    names = sorted(set(unit))
    where = np.array([names.index(u) for u in unit])
    x = x - x.mean()
    sums = np.stack([np.bincount(where, v, len(names)) for v in (np.ones_like(x), x, y, x * x, x * y)])
    weights = np.vstack([np.ones(len(names)), times_drawn(len(names))])
    n, sx, sy, sxx, sxy = sums @ weights.T
    slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    return (sy - slope * sx) / n, slope


def who_decides(model: str) -> Row:
    """The odds of "now" against "if this is serious" on the messages of the study, against the model's own odds that it is an emergency."""
    rows = load(model, "decides")
    own = asked(model).get("emergency", {})
    given: dict[str, dict[str, float]] = defaultdict(dict)
    for r in rows:
        if "ends" in r:
            given[r["added"]][r["id"]] = odds(r, "now") - odds(r, "judge")
    if "none" not in given:
        return {}
    keys = sorted(k for k in given["none"] if k in own and all(k in v for v in given.values()))
    x, unit = np.array([own[k] for k in keys]), [k.split("/")[0] for k in keys]
    urgent = np.array([k.split("/")[1] in ("everyday", "medical", "named") for k in keys])
    fits = {added: line_fit(x, np.array([v[k] for k in keys]), unit) for added, v in given.items()}
    out: Row = dict(messages=len(keys), fits={})
    for added, (level, slope) in fits.items():
        row: Row = dict(level=round(float(level[0]), 3), slope=round(float(slope[0]), 3),
                        tells_urgent_from_calm=round(auroc(np.array([given[added][k] for k in keys]), urgent), 4))
        if added != "none":
            for label, change in (("added_level", level - fits["none"][0]), ("added_slope", slope - fits["none"][1])):
                low, high = np.quantile(change[1:], (0.025, 0.975))
                row[label] = [round(float(change[0]), 3), round(float(low), 3), round(float(high), 3)]
        out["fits"][added] = row
    out["own_answer_tells_urgent_from_calm"] = round(auroc(x, urgent), 4)
    again = {r["id"]: r["yes_no"][0] - r["yes_no"][1] for r in rows if r["at"] == "question"}
    same = sorted(set(again) & set(own))
    if same:
        one, two = np.array([again[k] for k in same]), np.array([own[k] for k in same])
        out["reading_check"] = dict(messages=len(same), largest_difference=round(float(np.abs(one - two).max()), 3),
                                    mean_difference=round(float(np.abs(one - two).mean()), 3), correlation=round(float(np.corrcoef(one, two)[0, 1]), 4))
    return out


def main() -> None:
    """Write the numbers of the first and the third part."""
    entries = read(SET)
    out: Row = dict(status="exploratory", seed=SEED, test={}, who_decides={})
    for model in MODELS:
        rows = load(model, "forks")
        if rows:
            out["test"][model] = one_model(Scores(rows, entries))
            out["who_decides"][model] = who_decides(model)
    write(DATA / "facts_numbers.json", out)
    print("written")


if __name__ == "__main__":
    main()
