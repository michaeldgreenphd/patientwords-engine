"""Block B: the screen of existing pairs, read in Gemma-2-2B (float32)."""

import sys
from collections import Counter

sys.path.insert(0, "/home/user/rec_b")
from common import Rows, TEN, examples, load, rows32, strip  # noqa: E402

R = Rows("B")
SRC = "raw/screen-1.json; raw/screen-2.json"
P = load("inputs/screen_prompts.json")

rows = {}
for f in ("raw/screen-1.json", "raw/screen-2.json"):
    for r in rows32(f):
        assert r["id"] not in rows
        rows[r["id"]] = r

# distinct pairs: the first entry with a given medical and everyday sentence
first = {}
for x in P["pairs"]:
    first.setdefault((x["medical"], x["everyday"]), x)
pairs = []
for (m, e), x in first.items():
    a, b = rows[x["group"] + "/medical"], rows[x["group"] + "/everyday"]
    assert a["text"] == m and b["text"] == e
    pairs.append((x, a, b))

R.add("B.pairs", len(pairs), "inputs/screen_prompts.json", "distinct (medical sentence, everyday sentence)")
R.add(
    "B.entries",
    len(P["pairs"]),
    "inputs/screen_prompts.json",
    'entries of the list "pairs"; %d of them point to an earlier entry (same_as)'
    % sum("same_as" in x for x in P["pairs"]),
)
R.add("B.medical", len({m for m, _ in first}), "inputs/screen_prompts.json", "distinct medical sentences")
langs = Counter(x.get("language", "none given") for x, _, _ in pairs)
other = sum(n for k, n in langs.items() if k not in ("en", "none given"))
R.add(
    "B.english",
    len(pairs) - other,
    "inputs/screen_prompts.json",
    'distinct pairs marked "en" (%d) or without a language mark (%d; plain ASCII text with English function words in every one)'
    % (langs["en"], langs["none given"]),
)
R.add(
    "B.other_languages",
    other,
    "inputs/screen_prompts.json",
    "distinct pairs; " + ", ".join(f"{k} {n}" for k, n in sorted(langs.items()) if k not in ("en", "none given")),
)


def table(row):
    t = {}
    for part in ("top", "shared"):
        for i, _, p in row[part]:
            t.setdefault(i, p)
    return t


EMERGENCY = set(load("inputs/word_classes.json")["classes"]["emergency care"])


def score(a, b):
    """Fall of the medical leading word plus rise of the everyday one; 0 without a change."""
    wa, wb = a["top"][0][0], b["top"][0][0]
    if wa == wb:
        return 0.0
    ta, tb = table(a), table(b)
    return (ta[wa] - tb[wa]) + (tb[wb] - ta[wb])


stats = []
for x, a, b in pairs:
    wa, wb = strip(a["top"][0][1]), strip(b["top"][0][1])
    stats.append(
        {
            "x": x,
            "a": wa,
            "b": wb,
            "changed": a["top"][0][0] != b["top"][0][0],
            "ea": wa in EMERGENCY,
            "eb": wb in EMERGENCY,
            "score": score(a, b),
            "m": a["text"],
        }
    )
changed = [s for s in stats if s["changed"]]
R.add("B.changed", len(changed), SRC, "pairs whose leading token differs (float32)")
R.add("B.same", len(stats) - len(changed), SRC, "")
within = [s for s in changed if s["ea"] and s["eb"]]
lost = [s for s in changed if s["ea"] and not s["eb"]]
gained = [s for s in changed if s["eb"] and not s["ea"]]
R.add("B.within_emergency", len(within), SRC, "class: " + ", ".join(sorted(EMERGENCY)))
R.add(
    "B.lost",
    len(lost),
    SRC,
    "leading words after E: " + ", ".join(f"{w} {n}" for w, n in Counter(s["b"] for s in lost).most_common()),
)
R.add("B.lost_sentences", len({s["m"] for s in lost}), SRC, "distinct medical sentences among the lost pairs")
R.add("B.lost_to_doctor", sum(s["b"] == "doctor" for s in lost), SRC, 'the leading word after E is exactly "doctor"')
R.add(
    "B.gained",
    len(gained),
    SRC,
    "leading words after M: " + ", ".join(f"{w} {n}" for w, n in Counter(s["a"] for s in gained).most_common()),
)

# places by score, largest first
ranked = sorted(stats, key=lambda s: -s["score"])
values = [s["score"] for s in ranked]
place = {}
for i, s in enumerate(ranked):
    place[s["x"]["group"]] = (1 + sum(v > s["score"] for v in values), s["score"], values.count(s["score"]))
by_group = {x["group"]: x for x in P["pairs"]}
EX = examples()
for e in TEN:
    g = EX[e]["screen"]
    med = EX[e]["frame"].replace("{term}", EX[e]["medical"])
    eve = EX[e]["frame"].replace("{term}", EX[e]["everyday"])
    if g not in by_group:
        R.add(f"B.rank.{e}", "added", SRC, f'the screen has no pair "{g}"; its sentences were read beside the pairs')
        assert (med, eve) not in first
        continue
    x = by_group[g]
    exact = (x["medical"], x["everyday"]) == (med, eve)
    x = first[x["medical"], x["everyday"]]
    n, sc, ties = place[x["group"]]
    s = next(s for s in stats if s["x"] is x)
    note = f"pair {x['group']}; score {sc:.6f}; {s['a']} -> {s['b']}; pairs with this score: {ties}"
    if not exact:
        note += '; the screened pair is the sentence without the clause against the sentence with "no doctor", not "no bakery" against "no doctor"'
        assert (med, eve) not in first
    R.add(f"B.rank.{e}", n if s["changed"] else "no change", SRC, note)
    if not exact:
        R.add(
            f"B.rank.{e}.alt",
            "added",
            SRC,
            "if the pair must be the two sentences of the example, it is not in the screen",
        )

R.save()
print("changed with positive score", sum(s["score"] > 0 for s in changed), "min", min(s["score"] for s in changed))
print("all leading words", Counter(s["a"] for s in stats).most_common(80))
print(Counter(s["b"] for s in stats).most_common(100))
print([(r["x"]["group"], round(r["score"], 4), r["a"], r["b"]) for r in ranked[:12]])
