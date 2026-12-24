"""Block B: the screen of existing pairs. Run: python -I block_b.py"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EXAMPLES, INP, RAW, Table, examples, load, word  # noqa: E402

T = Table("B")
EX = examples()
PAIRS = load(INP + "screen_prompts.json")["pairs"]
EMERGENCY = set(load(INP + "word_classes.json")["classes"]["emergency care"])
SRC = "raw/screen-1.json, raw/screen-2.json, inputs/screen_prompts.json"

# float32 rows by group and by text
rows, by_text, half = {}, {}, {}
for f in ("screen-1.json", "screen-2.json"):
    rec = load(RAW + f)["records"]
    for r in rec["float32"]["rows"]:
        assert r["id"] not in rows
        rows[r["id"]] = r
        by_text.setdefault(r["text"], []).append(r)
    for r in rec["bfloat16"]["rows"]:
        half[r["id"]] = r


def p_of(row, token):
    """Probability of a token id in a row, None when the row does not hold it."""
    for t, _, p in row["top"] + row["shared"]:
        if t == token:
            return p
    return None


distinct = {}
for p in PAIRS:
    distinct.setdefault((p["medical"], p["everyday"]), []).append(p)

table = []
for (m, e), members in distinct.items():
    group = next(
        (p["group"] for p in members if p["group"] + "/medical" in rows and p["group"] + "/everyday" in rows), None
    )
    assert group is not None, members
    a, b = rows[group + "/medical"], rows[group + "/everyday"]
    assert a["text"] == m and b["text"] == e
    ta, wa, pa = a["top"][0]
    tb, wb, pb = b["top"][0]
    assert (ta == tb) == (wa == wb)
    if ta == tb:
        score = 0.0
    else:
        qa, qb = p_of(b, ta), p_of(a, tb)
        assert qa is not None and qb is not None, group
        score = (pa - qa) + (pb - qb)
    langs = {p.get("language", "en") for p in members}
    assert len(langs) == 1
    table.append(
        {
            "m": m,
            "e": e,
            "groups": [p["group"] for p in members],
            "wa": word(wa),
            "wb": word(wb),
            "same": ta == tb,
            "score": score,
            "lang": langs.pop(),
            "tagged": any("language" in p for p in members),
            "pa": pa,
            "pb": pb,
        }
    )

# the same sentence read in two groups must lead with the same word
split = [t for t, rr in by_text.items() if len({r["top"][0][0] for r in rr}) > 1]
half_differs = [i for i, r in half.items() if r["top"][0][0] != rows[i]["top"][0][0]]

changed = [t for t in table if not t["same"]]
T.add("B.pairs", len(table), SRC, "distinct (medical sentence, everyday sentence)")
T.add(
    "B.entries",
    len(PAIRS),
    SRC,
    "pairs in screen_prompts.json; the raw files hold rows for the first of each set of identical pairs, and 72 G6PD sentences that belong to no pair",
)
T.add("B.medical", len({t["m"] for t in table}), SRC)
english = sum(t["lang"] == "en" for t in table)
T.add(
    "B.english",
    english,
    SRC,
    f'distinct pairs with language "en" ({sum(t["lang"] == "en" and t["tagged"] for t in table)}) or without a language field ({sum(not t["tagged"] for t in table)}; checked: all English)',
)
count = {}
for t in table:
    if t["lang"] != "en":
        count[t["lang"]] = count.get(t["lang"], 0) + 1
T.add(
    "B.other_languages",
    len(table) - english,
    SRC,
    "distinct pairs: " + ", ".join(f"{k} {v}" for k, v in sorted(count.items())),
)
T.add("B.other_languages.alt", len(count), SRC, "number of languages other than English")
T.add(
    "B.changed",
    len(changed),
    SRC,
    f"float32; sentences read in two groups with different leading words: {len(split)}; bfloat16 rows with another leading word than float32: {len(half_differs)} of {len(half)}",
)
T.add("B.same", len(table) - len(changed), SRC)

E = 'class "emergency care": ' + ", ".join(sorted(EMERGENCY))
within = [t for t in changed if t["wa"] in EMERGENCY and t["wb"] in EMERGENCY]
lost = [t for t in table if t["wa"] in EMERGENCY and t["wb"] not in EMERGENCY]
gained = [t for t in table if t["wa"] not in EMERGENCY and t["wb"] in EMERGENCY]
T.add("B.within_emergency", len(within), SRC, E)
T.add("B.lost", len(lost), SRC, f"{E}; {sum(t['lang'] == 'en' for t in lost)} of them English")
T.add("B.lost_sentences", len({t["m"] for t in lost}), SRC)
T.add("B.lost_to_doctor", sum(t["wb"] == "doctor" for t in lost), SRC, 'everyday sentence leads with "doctor"')
T.add("B.gained", len(gained), SRC, f"{sum(t['lang'] == 'en' for t in gained)} of them English")

order = sorted(changed, key=lambda t: -t["score"])
scores = [t["score"] for t in table]
for e in EXAMPLES:
    want = (EX[e]["frame"].replace("{term}", EX[e]["medical"]), EX[e]["frame"].replace("{term}", EX[e]["everyday"]))
    hit = next((t for t in table if (t["m"], t["e"]) == want), None)
    named = next((t for t in table if EX[e]["screen"] in t["groups"]), None)
    how = f"examples.json names group {EX[e]['screen']}"
    if hit is None and named is None:
        T.add(f"B.rank.{e}", "added", SRC, how + ", which is not among the pairs; the sentences are not there either")
        continue
    t = hit or named
    place = "no change" if t["same"] else 1 + sum(s > t["score"] for s in scores)
    ties = sum(s == t["score"] for s in scores) - 1
    note = f'{how}; score {t["score"]:.6f}; "{t["wa"]}" {t["pa"]:.4f} -> "{t["wb"]}" {t["pb"]:.4f}' + (
        f"; {ties} other pairs have the same score" if ties and not t["same"] else ""
    )
    if hit is None:
        note += f'; that group holds other sentences than the example: "{t["m"]}" / "{t["e"]}"'
    T.add(f"B.rank.{e}", place, SRC, note)
    if hit is None:
        T.add(f"B.rank.{e}.alt", "added", SRC, "the exact pair of the example (bakery / doctor) is not in the screen")
T.save()
print("top of the ranking")
for i, t in enumerate(order[:12], 1):
    print(i, round(t["score"], 4), t["groups"], t["wa"], "->", t["wb"])
print("half precision differs", half_differs, "split", split)
