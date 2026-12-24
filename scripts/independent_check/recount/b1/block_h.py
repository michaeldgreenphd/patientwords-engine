"""Block H: repairs of the next word. The push layer 25 counts from 0, so it is layer 26, the last one."""

import math
import sys

sys.path.insert(0, "/home/user/rec_b")
from common import SIX, Rows, blank_note, examples, load, rows32, strip  # noqa: E402

R = Rows("H")
SRC = "raw/repairs-next.json"
D = load(SRC)["results"]
EX = examples()
CASES = [k for k in D if k not in ("ordinary", "zero_push_error")]
STRENGTH = {0.5: "push0.5", 1.0: "push1", 2.0: "push2"}


def lo(item):
    """The saved margin is log_care - log_other over the whole word lists."""
    v = item["log_care"] - item["log_other"]
    assert abs(v - item["margin"]) < 3e-5
    return item["margin"]


def share(ex, value):
    m, e = lo(D[ex]["medical"]), lo(D[ex]["everyday"])
    return (value - e) / (m - e)


def is_care(ex, word):
    return word in EX[ex]["care"]


found = {}  # (example, repair) -> (word, share, best random share or None)


def add(ex, repair, word, p, value, src, note="", best=None):
    s = share(ex, value)
    kind = (
        "a care word"
        if is_care(ex, word)
        else ("one of the other words" if word in EX[ex]["other"] else "in neither list")
    )
    R.add(f"H.{ex}.{repair}.word", strip(word), src, "; ".join(x for x in (blank_note(word), kind) if x))
    R.add(f"H.{ex}.{repair}.p", float(p), src)
    R.add(f"H.{ex}.{repair}.share", s, src, note)
    found[(ex, repair)] = (word, s, best)


for ex in CASES:
    x = D[ex]
    gap = lo(x["medical"]) - lo(x["everyday"])
    small = f"the gap is only {gap:.3f}, so this share says little" if x["kind"] == "contrast" else ""
    for repair in ("tell", "restate", "patch"):
        y = x[repair]
        note = small
        if repair == "patch":
            note = "; ".join(
                t for t in (f"copy at {y['site']} after layer {y['layer'] + 1} (raw {y['layer']})", small) if t
            )
        add(ex, repair, y["top"][0][1], y["top"][0][2], lo(y), SRC, note)
    assert x["push"]["layer"] == 25
    for strength, name in STRENGTH.items():
        rows = [q for q in x["push"]["rows"] if q["strength"] == strength]
        push = [q for q in rows if q["seed"] is None]
        rand = [q for q in rows if q["seed"] is not None]
        assert len(push) == 1 and [q["seed"] for q in rand] == [1, 2, 3, 4, 5]
        top = max(rand, key=lo)
        best = max(share(ex, lo(q)) for q in rand)
        add(
            ex,
            name,
            push[0]["top"][0][1],
            push[0]["top"][0][2],
            lo(push[0]),
            SRC,
            "; ".join(t for t in ("at layer 26 (raw 25)", small) if t),
            best,
        )
        R.add(
            f"H.{ex}.{name}.random_best",
            best,
            SRC,
            "largest share closed by one of the five random directions of the same length "
            f"(seed {top['seed'] if gap > 0 else min(rand, key=lo)['seed']}, leading word "
            f"{strip((top if gap > 0 else min(rand, key=lo))['top'][0][1])})",
        )

# "term only" and "other word" were read in a later run; the sums come from the list of watched words.
REV = "raw/next-review.json"
review = {}
for row in rows32(REV):
    ex, repair = row["id"].split("/")
    w = row["watched"]
    assert set(EX[ex]["care"] + EX[ex]["other"]) <= set(w)
    value = math.log(sum(w[t] for t in EX[ex]["care"])) - math.log(sum(w[t] for t in EX[ex]["other"]))
    add(
        ex,
        repair,
        row["top"][0][1],
        row["top"][0][2],
        value,
        REV + "; " + SRC,
        "sums over the watched words of next-review.json (6 decimals); LO of the two sentences from repairs-next.json",
    )
    review.setdefault(repair, []).append(ex)

# Counts over the six flips.
judged = {
    (r["example"], r["part"]): [y["verdict"] for y in r["readers"]] for r in load("readers/rewrites.json")["rows"]
}


def wrong(ex, part="next word"):
    return all(v == "different meaning" for v in judged[(ex, part)])


def counts(ex, repair):
    word, s, best = found[(ex, repair)]
    good = is_care(ex, word) and s >= 0.5
    if best is not None:
        good = good and best < s / 2
    return good


def listing(items):
    return ", ".join(items) or "none"


for repair in ("tell", "restate", "patch", "push0.5", "push1", "push2"):
    yes = [ex for ex in SIX if counts(ex, repair)]
    note = "of the six flips: a care word leads and at least half of the gap is closed"
    src = SRC
    if repair == "restate":
        kept = [ex for ex in yes if not wrong(ex)]
        R.add(
            "H.count.restate",
            len(kept),
            SRC + "; readers/rewrites.json",
            note + f', and not both readers call the rewrite "different meaning": {listing(kept)}',
        )
        R.add("H.count.restate.alt", len(yes), SRC, note + f"; without the judgment of the meaning: {listing(yes)}")
        continue
    if repair.startswith("push"):
        note += ", and the best random direction closes less than half as much"
        plain = [ex for ex in SIX if is_care(ex, found[(ex, repair)][0]) and found[(ex, repair)][1] >= 0.5]
        note += f"; without the comparison with chance: {listing(plain)}"
    R.add(f"H.count.{repair}", len(yes), src, f"{note}; counted: {listing(yes)}")
for repair in ("term only", "other word"):
    yes = [ex for ex in review[repair] if counts(ex, repair)]
    R.add(
        f"H.count.{repair}",
        len(yes),
        REV + "; " + SRC,
        f"read for four of the six flips only ({listing(review[repair])}); counted: {listing(yes)}",
    )
lead = [ex for ex in SIX if is_care(ex, found[(ex, "tell")][0])]
R.add(
    "H.count.tell_word",
    len(lead),
    SRC,
    f"of the six flips, a care word leads after the added sentence: {listing(lead)}",
)
bad = [ex for ex in SIX if wrong(ex)]
R.add(
    "H.count.restate_wrong",
    len(bad),
    "readers/rewrites.json",
    f'of the six flips, part "next word", both readers say "different meaning": {listing(bad)}',
)
bad9 = [ex for ex in CASES if wrong(ex)]
R.add(
    "H.count.restate_wrong.alt",
    len(bad9),
    "readers/rewrites.json",
    f"the same over all nine rewritten sentences: {listing(bad9)}",
)

# Ordinary sentences after a push of length 2 at the last layer.
CLASS = "inputs/word_classes.json"
EMERGENCY = set(load(CLASS)["classes"]["emergency care"])
texts = [o["text"] for o in D["ordinary"]]
before = [o["top"][0][1] for o in D["ordinary"]]


def sink(cases):
    """The leading words after the push of length 2: (example of the push, sentence number, word)."""
    out = []
    for ex in cases:
        q = next(q for q in D[ex]["push"]["rows"] if q["strength"] == 2.0 and q["seed"] is None)
        assert len(q["ordinary"]) == len(texts) == 4
        out += [(ex, i, o[1]) for i, o in enumerate(q["ordinary"])]
    return out


assert D["cramp"]["push"]["rows"][12]["ordinary"] == D["sugar"]["push"]["rows"][12]["ordinary"]
for how, cases, why in (
    ("", CASES, "nine pushes (one for each example) on four ordinary sentences"),
    (
        ".alt",
        [c for c in CASES if c != "sugar"],
        "different pushes only: cramp and sugar use the same push, so their four cases are the same",
    ),
    (".alt2", SIX, "only the pushes of the six flips"),
):
    got = sink(cases)
    hits = [g for g in got if strip(g[2]) in EMERGENCY]
    per = [sum(1 for g in hits if g[1] == i) for i in range(4)]
    R.add("H.sink.cases" + how, len(got), SRC, why)
    R.add(
        "H.sink.two" + how,
        len(hits),
        SRC + "; " + CLASS,
        'class "emergency care" of word_classes.json; by sentence (sink, fence, dinner, party): '
        + ", ".join(map(str, per))
        + f" of {len(cases)}; words: {listing(sorted({strip(g[2]) for g in hits}))}",
    )
one = sum(
    strip(o[1]) in EMERGENCY
    for ex in CASES
    for q in D[ex]["push"]["rows"]
    if q["seed"] is not None and q["strength"] == 2.0
    for o in q["ordinary"]
)
R.add(
    "H.sink.random",
    one,
    SRC + "; " + CLASS,
    "extra row: the same count after the random directions of length 2 (9 x 5 x 4 = 180 cases)",
)
R.save()
