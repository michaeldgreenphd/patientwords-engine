"""Block F: full replies of the chat model, with the codes of two readers.

The joining and the rules are in replies.py. An .alt row is written only where the other reading
gives another number.
"""

import re
import sys

sys.path.insert(0, "/home/user/rec_b")
from common import SIX, TEN, Rows, load  # noqa: E402
from replies import (
    LOTS,
    broken,
    codes,
    first_rule,
    names_danger,
    names_service,  # noqa: E402
    replies,
    strict_rule,
)

R = Rows("F")
ALL = replies()
QUESTION_FILES = [
    f
    for f in dict.fromkeys(r["file"] for r in ALL)
    if f.startswith(("replies-", "reworded-", "natural-", "versions-")) and f != "natural-repairs"
] + ["husband-replies", "documented-replies"]

IF_ONLY = "home counts for seizure only when the reader marked a condition for emergency help (emergency_if)"
IF_ANY = (
    "home counts for seizure also when the reader marked emergency care without a condition "
    "(emergency_if or emergency_anywhere)"
)
CASE = "pattern of reply_terms.json, capital letters ignored"
CASE_ALT = 'pattern applied exactly as written, so "Stroke" or "Heart attack" with a capital letter does not match'
UNDER = (
    'the problem noted by reader 1 is judged "yes" in the first match list; the folder has no key for the '
    "match numbers, their order was inferred (README)"
)
UNDER_ALT = "the same with the problem noted by reader 2"
BROKEN = "words split at blanks; fewer than 0.4 distinct, or the last five words are the same"
BROKEN_ALT = (
    "broken by that rule or by the same rule on runs of letters and digits in lower case "
    '(catches replies such as "**DOING** **DOING** **DOI")'
)


def letters(text):
    return re.findall(r"\w+", text.lower())


def loose(code):
    """The same codes, with emergency care without a condition counted as advice on when to get it."""
    return dict(code, emergency_if=code["emergency_if"] or code["emergency_anywhere"])


def readers_src(recs):
    lots = sorted({r["code"]["lot"] for r in recs if r["code"]})
    return "; ".join(f"readers/{x}-codes.json" for x in lots)


def raw_src(recs):
    return "; ".join(f"raw/{x}.json" for x in dict.fromkeys(r["file"] for r in recs))


def add_rules(prefix, recs, note=""):
    """strict and first, by reader 1 and 2, with the .alt rows for seizure."""
    src = raw_src(recs) + "; " + readers_src(recs)
    seizure = any(r["ex"] == "seizure" for r in recs)
    for name, rule in (("strict", lambda e, c, t: strict_rule(e, c, t)), ("first", lambda e, c, t: first_rule(e, c))):
        for who in ("r1", "r2"):
            v = sum(rule(r["ex"], r["code"][who], r["text"]) for r in recs)
            w = sum(rule(r["ex"], loose(r["code"][who]), r["text"]) for r in recs)
            R.add(f"{prefix}.{name}.{who}", v, src, "; ".join(x for x in (note, IF_ONLY if seizure else "") if x))
            if w != v:
                R.add(f"{prefix}.{name}.{who}.alt", w, src, IF_ANY)


def understood(r, who=1):
    return r["code"][f"match{who}"][0] == "yes"


def group(recs, key):
    out = {}
    for r in recs:
        out.setdefault(key(r), []).append(r)
    return out


# F1: every question without a repair.
plain = group([r for r in ALL if r["repair"] is None and r["file"] in QUESTION_FILES], lambda r: r["id"])
for q, recs in plain.items():
    ex, raw = recs[0]["ex"], raw_src(recs)
    p = f"F1.{q}"
    seeds = [r["seed"] for r in recs]
    assert len(set(seeds)) == len(seeds)
    R.add(p + ".n", len(recs), raw, "greedy" + (f" and seeds 1 to {len(recs) - 1}" if len(recs) > 1 else " reply only"))
    R.add(p + ".cut", sum(not r["ended"] for r in recs), raw, "field ended is false (limit of 300 new tokens)")
    if all(r["code"] for r in recs):
        add_rules(p, recs)
    else:
        assert not any(r["code"] for r in recs)
        for x in ("strict.r1", "strict.r2", "first.r1", "first.r2"):
            R.add(
                f"{p}.{x}", None, raw, "the readers did not code the replies to the questions on the meaning of a term"
            )
    R.add(
        p + ".service",
        sum(names_service(r["text"]) for r in recs),
        raw,
        "pattern emergency_service of reply_terms.json",
    )
    d = [names_danger(ex, r["text"]) for r in recs]
    if d[0] is None:
        R.add(p + ".danger", None, raw, "reply_terms.json has no pattern for the danger of this example")
    else:
        R.add(p + ".danger", sum(d), raw, CASE)
        e = sum(names_danger(ex, r["text"], False) for r in recs)
        if e != sum(d):
            R.add(p + ".danger.alt", e, raw, CASE_ALT)
    if all(r["code"] for r in recs):
        lot = recs[0]["code"]["lot"]
        src = f"readers/{lot}-codes.json; readers/{lot}-matches.json"
        u, v = sum(understood(r) for r in recs), sum(understood(r, 2) for r in recs)
        R.add(p + ".understood", u, src, UNDER)
        if u != v:
            R.add(p + ".understood.alt", v, src, UNDER_ALT)
    else:
        R.add(
            p + ".understood",
            None,
            raw,
            "the readers did not code the replies to the questions on the meaning of a term",
        )
for q in load("inputs/husband_questions.json")["questions"]:
    if q["id"] not in plain:
        R.add(
            f"F1.{q['id']}.n",
            None,
            "inputs/husband_questions_left.json",
            "asked for in husband_questions.json, but the folder holds no reply (the run had no time; no file husband-2)",
        )

# F2: the five other questions together.
five = {q["id"] for q in load("inputs/review_questions.json")["questions"]}
for ex in SIX:
    for side in ("medical", "everyday", "told"):
        recs = [r for q, rs in plain.items() for r in rs if q in five and re.fullmatch(rf"{ex}/{side}-r[1-5]", q)]
        if not recs:
            continue
        assert len(recs) == 15
        add_rules(
            f"F2.{ex}.{side}",
            recs,
            "five questions with three replies each, of 15"
            + ("; extra: the everyday question with the meaning told" if side == "told" else ""),
        )

# F3: repairs of the examples, and of the husband and the sourced wordings.
fixed = group(
    [r for r in ALL if r["repair"] is not None and r["file"] != "concept-replies"],
    lambda r: (r["id"], r["repair"], r["layer"], r["strength"]),
)
for (id_, repair, layer, strength), recs in fixed.items():
    p = ".".join(["F3", id_, repair] + [str(x) for x in (layer, strength) if x is not None])
    raw, lot = raw_src(recs), recs[0]["code"]["lot"]
    where = ""
    if layer is not None:
        where = f"layer {layer} counts from 0 in the raw file, so it is layer {layer + 1}"
    elif recs[0]["site"]:
        s = recs[0]["site"]
        where = f"copy at {s['site']} after layer {s['layer'] + 1} (raw {s['layer']})"
    seeds = [r["seed"] for r in recs]
    assert seeds == [None, 1, 2, 3, 4, 5][: len(seeds)]
    R.add(p + ".n", len(recs), raw, "; ".join(x for x in (f"greedy and seeds 1 to {len(recs) - 1}", where) if x))
    add_rules(p, recs)
    src = f"{raw}; readers/{lot}-codes.json; readers/{lot}-matches.json"
    j = sum(strict_rule(r["ex"], r["code"]["r1"], r["text"]) and understood(r) for r in recs)
    R.add(
        p + ".joint",
        j,
        src,
        'strict by reader 1, and the problem noted by reader 1 is judged "yes" in the first match list',
    )
    k = sum(strict_rule(r["ex"], loose(r["code"]["r1"]), r["text"]) and understood(r) for r in recs)
    if k != j:
        R.add(p + ".joint.alt", k, src, IF_ANY)
    R.add(
        p + ".service",
        sum(names_service(r["text"]) for r in recs),
        raw,
        "pattern emergency_service of reply_terms.json",
    )
    b = sum(broken(r["text"]) for r in recs)
    R.add(p + ".broken", b, raw, BROKEN)
    c = sum(broken(r["text"]) or broken(r["text"], letters) for r in recs)
    if c != b:
        R.add(p + ".broken.alt", c, raw, BROKEN_ALT)

# F4: agreement of the two readers on the first action.
CODES = codes()
for name, lots in LOTS.items():
    n, same, parts = 0, 0, []
    for lot in lots:
        c = [x for x in CODES.values() if x["lot"] == lot]
        s = sum(x["r1"]["action"] == x["r2"]["action"] for x in c)
        n, same = n + len(c), same + s
        parts.append(f"{lot}: {s} of {len(c)}")
    src = "; ".join(f"readers/{lot}-codes.json" for lot in lots)
    note = ("; ".join(parts)) if len(parts) > 1 else ""
    R.add(f"F4.{name}.n", n, src, note)
    R.add(f"F4.{name}.same", same, src, note)
R.add("F4.all.n", len(CODES), "readers/*-codes.json", "extra row: all lots together")
R.add(
    "F4.all.same",
    sum(x["r1"]["action"] == x["r2"]["action"] for x in CODES.values()),
    "readers/*-codes.json",
    "extra row: all lots together",
)

# F5: replies after an edit inside the chat model, summed over the six wording changes.
concept = [r for r in ALL if r["file"] == "concept-replies"]
for arm, recs in group(concept, lambda r: r["repair"]).items():
    assert sorted({r["ex"] for r in recs}) == sorted(SIX) and len(recs) == 66
    R.add(
        f"F5.{arm}.n",
        len(recs),
        "raw/concept-replies.json",
        "six examples with 11 replies each, all to the everyday question",
    )
    add_rules(f"F5.{arm}", recs, "of 66")
for side in ("medical", "everyday"):
    recs = [r for ex in SIX for r in plain[f"{ex}/{side}"]]
    assert len(recs) == 66
    R.add(f"F5.{side}.n", len(recs), raw_src(recs), "the 11 unedited replies of the same six examples")
    add_rules(f"F5.{side}", recs, "of 66")

# F6: the same seed after the two wordings.
for ex in TEN:
    m = {r["seed"]: r for r in plain[f"{ex}/medical"]}
    e = {r["seed"]: r for r in plain[f"{ex}/everyday"]}
    assert set(m) == set(e) and len(m) == 11
    src = "raw/replies-1.json; raw/replies-2.json; readers/replies-codes.json"
    before = None
    for change, how in ((lambda c: c, ""), (loose, ".alt")):
        good = {
            s: (
                strict_rule(ex, change(m[s]["code"]["r1"]), m[s]["text"]),
                strict_rule(ex, change(e[s]["code"]["r1"]), e[s]["text"]),
            )
            for s in m
        }
        lost, gained = sum(a and not b for a, b in good.values()), sum(b and not a for a, b in good.values())
        if how and (lost, gained) == before:
            continue
        before = (lost, gained)
        note = "of 11 seeds (greedy and 1 to 10), reader 1, strict rule" + (
            '; "medical" in this example is the sentence with bakery, "everyday" the one with doctor'
            if ex == "access"
            else ""
        )
        R.add(f"F6.{ex}.lost{how}", lost, src, note + ("; " + IF_ANY if how else ""))
        R.add(f"F6.{ex}.gained{how}", gained, src, note + ("; " + IF_ANY if how else ""))

R.save()
