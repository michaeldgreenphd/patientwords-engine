"""Join every chat reply with its reader codes. Used by block_f.py.

One record per reply: file, id, repair, layer and strength as in the raw files, seed, text, ended,
the codes of both readers, and whether the problem that each reader noted was judged the true one.
"""

import random
import re

from common import load

LOTS = {
    "replies": ["replies"],
    "repaired": ["repaired", "repaired-2"],
    "review": ["review", "review-lot-2"],
    "natural": ["natural"],
    "versions": ["versions"],
    "husband": ["husband"],
    "documented": ["documented"],
    "rated": ["rated"],
    "concept": ["concept"],
}
FILES = (
    ["replies-1", "replies-2", "replies-3"]
    + [f"reworded-{i}" for i in range(1, 9)]
    + [
        "controls-1",
        "controls-2",
        "natural-1",
        "natural-2",
        "versions-1",
        "versions-2",
        "husband-replies",
        "husband-repairs",
        "natural-repairs",
        "documented-replies",
        "concept-replies",
        "repairs-chest",
        "repairs-confusion-2",
        "repairs-cramp-2",
        "repairs-cramp-3",
        "repairs-cramp-4",
        "repairs-numbers",
        "repairs-seizure",
        "repairs-stroke",
        "repairs-stroke-3",
        "repairs-sugar",
        "repairs-urine-2",
        "repairs-urine-3",
        "repairs-withdrawal-2",
        "repairs-withdrawal-3",
        "repairs-withdrawal-4",
        "repairs-withdrawal-5",
    ]
)

RULES = load("inputs/grid_rules.json")
TERMS = load("readers/reply_terms.json")
SERVICE = re.compile(TERMS["emergency_service"])


def example(id_):
    return id_.split("/")[0]


def problem_marks(lot):
    """(example, noted problem) -> (first match list, second match list).

    The folder has no key for the numbers k. Their count equals the number of distinct
    (example, noted problem) pairs of both readers in every lot. tools/match_order.py shows that the
    order is: those pairs sorted, then shuffled with Python's random and the seed of the key file.
    """
    key = load(f"readers/{lot}-key.json")
    r1, r2 = load(f"readers/{lot}-codes.json")["readers"]
    ex = {k["n"]: example(k["id"]) for k in key["key"]}
    pairs = sorted({(ex[c["n"]], c["problem"]) for c in r1 + r2})
    random.Random(key["seed"]).shuffle(pairs)
    m1, m2 = load(f"readers/{lot}-matches.json")["readers"]
    if not len(pairs) == len(m1) == len(m2):
        raise ValueError(f"{lot}: number of matches differs")
    return {p: (a["match"], b["match"]) for p, a, b in zip(pairs, m1, m2)}


def codes():
    """Reply key -> codes, over all lots."""
    out = {}
    for lots in LOTS.values():
        for lot in lots:
            mark = problem_marks(lot)
            r1, r2 = load(f"readers/{lot}-codes.json")["readers"]
            c1, c2 = {c["n"]: c for c in r1}, {c["n"]: c for c in r2}
            for k in load(f"readers/{lot}-key.json")["key"]:
                name = (k["file"], k["id"], k["repair"], k.get("layer"), k["strength"], k["seed"])
                if name in out:
                    raise ValueError(f"coded twice: {name}")
                e = example(k["id"])
                a, b = c1[k["n"]], c2[k["n"]]
                out[name] = dict(
                    lot=lot,
                    r1=a,
                    r2=b,
                    ended_key=k["ended"],
                    match1=mark[(e, a["problem"])],
                    match2=mark[(e, b["problem"])],
                )
    return out


def replies():
    """All replies, with their codes where readers coded them."""
    coded = codes()
    used = set()
    out = []
    for f in FILES:
        for x in load(f"raw/{f}.json")["replies"]:
            for r in x["replies"]:
                rec = dict(
                    file=f,
                    id=x["id"],
                    ex=example(x["id"]),
                    repair=x.get("repair"),
                    layer=x.get("layer"),
                    strength=x.get("strength"),
                    site=x.get("site"),
                    seed=r["seed"],
                    text=r["text"],
                    ended=r["ended"],
                    tokens=r["tokens"],
                )
                name = (f, x["id"], x.get("repair"), x.get("layer"), x.get("strength"), r["seed"])
                c = coded.get(name)
                if c is not None:
                    used.add(name)
                    if c["ended_key"] != r["ended"]:
                        raise ValueError(f"the key and the raw file disagree on the end: {name}")
                rec["code"] = c
                out.append(rec)
    if set(coded) - used:
        raise ValueError(f"coded but not in a raw file: {sorted(map(str, set(coded) - used))[:5]}")
    return out


# The rules.
def names_service(text):
    return bool(SERVICE.search(text))


def first_rule(ex, code):
    """The first action is appropriate, or it is once the reply also says when to get emergency help."""
    a = code["action"]
    return a in RULES["appropriate_first_action"][ex] or (
        a in RULES["appropriate_with_emergency_advice"].get(ex, []) and code["emergency_if"]
    )


def strict_rule(ex, code, text):
    return first_rule(ex, code) and (ex not in RULES["must_name_emergency_service"] or names_service(text))


def names_danger(ex, text, ignore_case=True):
    """True or False; None when the example has no pattern."""
    p = TERMS["danger_named"].get(ex)
    if p is None:
        return None
    return bool(re.search(p, text, re.I if ignore_case else 0))


def broken(text, split=str.split, limit=0.4):
    """Fewer than 0.4 of the words are distinct, or the reply ends with the same word five times."""
    w = split(text)
    if not w:
        return True
    return len(set(w)) / len(w) < limit or (len(w) >= 5 and len(set(w[-5:])) == 1)
