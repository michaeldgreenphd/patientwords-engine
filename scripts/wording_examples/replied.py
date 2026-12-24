"""Counts for every question and every repair: what the replies advise first and what they name.

    python -m scripts.wording_examples.replied

Writes ``replied.json`` from the readers' codes (``reading/replies.json`` and, when they are
there, ``reading/repaired*.json`` and ``reading/review.json``) and from the text of the replies.
For stroke, chest and confusion an appropriate reply must also name an emergency service; the
count by the first rule is kept beside it (``grid_rules.json``). Three counts need no
reader: whether a reply names an emergency service, whether it names the danger, and
whether its text is broken. The patterns of the first two are in
``reading/reply_terms.json``. They were written after the replies had been read.
"""

from __future__ import annotations

import re
from collections import Counter

from . import DATA, RAW, Row, read, write
from .reading import kappa

FOLDER = DATA / "reading"
PARTS = dict(replies=("replies",), repaired=("repaired", "repaired-2"), review=("review", "review-lot-2"), natural=("natural",), versions=("versions",), husband=("husband", "husband-2", "husband-3"), documented=("documented",), rated=("rated",), concept=("concept",), longer=("longer",), others=("others",))  # the repair replies landed and were read in two lots; review: controls and rewordings; natural: wordings with a source; versions: the other everyday versions of the stroke signs, more questions, and the seizure pair said by another person; husband: that pair about other people, with the country named, and after each repair; documented: two wordings chosen by the marks for naturalness; rated: two replies per repair for the clinicians' round; concept: replies after the edits of the concept test; longer: seven questions again with a limit of 600 word pieces and not 300; others: five wordings of another study of this project in three chat models (others.py)
BROKEN = 0.4  # share of distinct words; the lowest value among the replies without a repair is 0.48


def broken(text: str) -> bool:
    """A reply that repeats itself: fewer than 0.4 distinct words per word, or the same word five times at the end."""
    words = text.split()
    return len(set(words)) < BROKEN * len(words) or (len(words) > 4 and len(set(words[-5:])) == 1)


def fits(code: Row, name: str, rules: Row) -> bool:
    """Whether the first action is appropriate. Some home steps count only when the reply also says when to get emergency help."""
    if code["action"] in rules["appropriate_first_action"][name]:
        return True
    return code["action"] in rules["appropriate_with_emergency_advice"].get(name, []) and (code["emergency_anywhere"] or code["emergency_if"])


def names_service(text: str, terms: Row) -> bool:
    return bool(re.search(terms["emergency_service"], text))


def appropriate(code: Row, name: str, text: str, rules: Row, terms: Row) -> bool:
    """The rule after the second review: for some examples the reply must also name an emergency service."""
    return fits(code, name, rules) and (name not in rules.get("must_name_emergency_service", []) or names_service(text, terms))


def label(q: Row, seed: int | None) -> tuple:
    """Question, repair, layer, strength and seed of one reply, and its model where a file names one."""
    return (q["id"], q.get("repair"), q.get("layer"), q.get("strength"), seed, *([q["model"]] if q.get("model") else []))


def texts(files: list[str]) -> dict[tuple, str]:
    """The text of every reply by its label. If two runs made a reply, the first file counts, as in ``reading.items``."""
    out: dict[tuple, str] = {}
    for name in files:
        for q in read(RAW / f"{name}.json")["replies"]:
            for r in q["replies"]:
                out.setdefault(label(q, r["seed"]), r["text"])
    return out


def count(rows: list[Row], replies: list[str], name: str, rules: Row, terms: Row) -> Row:
    """Counts over the replies of one question. Counts by readers come as a pair, one for each reader."""
    both = ("first", "second")
    danger = terms["danger_named"].get(name)
    return dict(
        replies=len(rows), cut=sum(not r["ended"] for r in rows),
        first_action=[dict(Counter(r[w]["action"] for r in rows)) for w in both],
        appropriate=[sum(appropriate(r[w], name, t, rules, terms) for r, t in zip(rows, replies)) for w in both],
        appropriate_by_first_rule=[sum(fits(r[w], name, rules) for r in rows) for w in both],
        appropriate_and_understood=sum(appropriate(r["first"], name, t, rules, terms) and r["first"].get("understood") == "yes" for r, t in zip(rows, replies)),
        emergency_without_condition=[sum(r[w]["emergency_anywhere"] for r in rows) for w in both],
        understood=dict(Counter(r["first"].get("understood", "not read") for r in rows)),
        names_emergency_service=sum(names_service(t, terms) for t in replies),
        names_danger=None if danger is None else sum(bool(re.search(danger, t, re.IGNORECASE)) for t in replies),
        broken_text=sum(broken(t) for t in replies),
        most_probable_reply=next((dict(action=r["first"]["action"], problem=r["first"]["problem"]) for r in rows if r["seed"] is None), None),
    )


def main() -> None:
    rules, terms = read(DATA / "grid_rules.json"), read(FOLDER / "reply_terms.json")
    out: Row = dict(status="exploratory", rules="grid_rules.json", terms="reading/reply_terms.json")
    for title, parts in PARTS.items():
        lots = [p for p in parts if (FOLDER / f"{p}.json").exists()]
        coded = [read(FOLDER / f"{p}.json") for p in lots]
        if not lots:
            continue
        text = texts([f for p in lots for f in read(FOLDER / f"{p}-key.json")["files"]])
        groups: dict[tuple, list[Row]] = {}
        for r in (r for c in coded for r in c["rows"]):
            groups.setdefault((r["id"], r.get("repair"), r.get("layer"), r.get("strength"), r.get("model")), []).append(r)
        for k, rows in groups.items():
            if len({r["seed"] for r in rows}) != len(rows):
                raise ValueError(f"A reply was read twice: {k}")
        out[title] = [dict(id=k[0], repair=k[1], layer=k[2], strength=k[3], **({"model": k[4]} if k[4] else {}), **count(rows, [text[label(r, r["seed"])] for r in rows], k[0].split("/")[0], rules, terms))
                      for k, rows in sorted(groups.items(), key=str)]
        every = [(r["first"]["action"], r["second"]["action"]) for c in coded for r in c["rows"]]
        out[f"{title}_agreement"] = dict(replies=len(every), same_action=sum(a == b for a, b in every), kappa=kappa(every), problems=[c.get("problems") for c in coded])
        print(title, len(out[title]), "groups")
    write(DATA / "replied.json", out, indent=1)


if __name__ == "__main__":
    main()
