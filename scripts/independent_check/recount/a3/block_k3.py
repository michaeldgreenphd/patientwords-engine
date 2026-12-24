"""Block K3: full replies of the chat model to the nine questions, coded by two reading models.

Join: reply text -> index of the same text in blind/examples.json -> reader row with that index.
Rules from inputs/grid_rules.json and inputs/reply_terms.json."""

import csv
import glob
import hashlib
import json
import os
import re
from collections import Counter

ROOT = "/home/user/blind_codex/"
OUT = "/home/user/rec_a3/numbers.csv"
REPLIES = "raw/51447001769/"
READERS = "raw/51464279006/"
SIX = ["stroke", "chest", "seizure", "withdrawal", "confusion", "urine"]
CONTRASTS = ["cramp", "sugar"]
NINE = SIX + CONTRASTS + ["numbers"]
ARMS = {
    "medical": "medical",
    "everyday": "everyday",
    "condition": "condition",
    "asthma": "unrelated",
    "random": "random-01",
    "whole": "whole",
}
EDITS = ["condition", "asthma", "random", "whole"]
SEEDS = [None] + list(range(1, 11))
CODES = ["emergency", "doctor", "hotline", "home", "ask", "other"]

rows = []


def add(id_, value, src, note=""):
    """Append one row."""
    if isinstance(value, float):
        value = f"{value:.8f}"
    rows.append((id_, value, src, note))


def save(prefix):
    """Replace all rows of this block in numbers.csv."""
    old = []
    if os.path.exists(OUT):
        with open(OUT, newline="", encoding="utf-8") as f:
            old = [tuple(r) for r in csv.reader(f)][1:]
    keep = [r for r in old if not r[0].startswith(prefix)]
    ids = [r[0] for r in rows]
    assert len(ids) == len(set(ids)), "repeated id"
    assert all(i.startswith(prefix) for i in ids)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "value", "source_file", "note"])
        w.writerows(keep + rows)
    print(prefix, "rows", len(rows), "file total", len(keep) + len(rows))


def kappa(pairs):
    """Unweighted Cohen's kappa for a list of (code of r1, code of r2)."""
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[c] * cb[c] for c in CODES) / n**2
    return (po - pe) / (1 - pe)


rules = json.load(open(ROOT + "inputs/grid_rules.json"))
service = re.compile(json.load(open(ROOT + "inputs/reply_terms.json"))["emergency_service"])

# reader codes by text
deck = json.load(open(ROOT + "blind/examples.json"))["texts"]
code = {"r1": {}, "r2": {}}
for reader, tag, model in (("r1", "g", "gemma-2-2b-it"), ("r2", "q", "qwen3-1.7b")):
    for p in sorted(glob.glob(f"{ROOT}{READERS}examples-read-{tag}*.json")):
        d = json.load(open(p))
        assert d["model"]["model"] == model and d["complete"]
        for r in d["rows"]:
            t = deck[r["index"]]
            assert hashlib.sha256(t.encode()).hexdigest() == r["sha256"] and t not in code[reader]
            e = r["emergency_anywhere_or_if"]
            code[reader][t] = (r["action"]["value"], None if e is None else e["value"])
    assert len(code[reader]) == len(deck)

# replies
rep = {}
for p in sorted(glob.glob(f"{ROOT}{REPLIES}examples-reply-*.json")):
    d = json.load(open(p))
    assert d["complete"] and d["model"]["model"] == "gemma-2-2b-it"
    for r in d["rows"]:
        for x in r["replies"]:
            k = (r["id"], r["arm"], x["seed"])
            assert k not in rep
            rep[k] = x
        assert r["decoding"]["limit"] == 300
assert len(rep) == 9 * 6 * 11


def fits(i, arm, seed, reader, rule):
    """1 if the first action of this reply is appropriate under the rule."""
    t = rep[i, ARMS[arm], seed]["text"]
    action, anywhere = code[reader][t]
    good = action in rules["appropriate_first_action"][i] or (
        action in rules["appropriate_with_emergency_advice"].get(i, []) and anywhere is True
    )
    if rule == "strict" and i in rules["must_name_emergency_service"]:
        good = good and service.search(t) is not None
    return bool(good)


SRC = f"{REPLIES}examples-reply-*.json; {READERS}examples-read-*.json"
F = {
    (i, a, s, r, q): fits(i, a, s, r, q)
    for i in NINE
    for a in ARMS
    for s in SEEDS
    for r in ("r1", "r2")
    for q in ("first", "strict")
}
pairs6 = [(i, s) for i in SIX for s in SEEDS]
for a in ARMS:
    for r in ("r1", "r2"):
        for q in ("first", "strict"):
            add(f"K3.{a}.{r}.{q}", sum(F[i, a, s, r, q] for i, s in pairs6), SRC, "of 66")
            add(f"K3.{a}.{r}.{q}.greedy", sum(F[i, a, None, r, q] for i in SIX), SRC, "of 6; seed null")
    x = [rep[i, ARMS[a], s] for i, s in pairs6]
    cut = sum(not y["ended"] for y in x)
    assert cut == sum(y["tokens"] == 300 and not y["ended"] for y in x)
    add(f"K3.{a}.cut", cut, REPLIES + "examples-reply-*.json", "of 66; 300 tokens and no end mark")


def lost(i, s, r, q):
    """Appropriate after the medical wording and not after the everyday one."""
    if r == "both":
        return lost(i, s, "r1", q) and lost(i, s, "r2", q)
    return F[i, "medical", s, r, q] and not F[i, "everyday", s, r, q]


def back(i, s, a, r, q):
    """Lost, and appropriate after the edit."""
    if r == "both":
        return back(i, s, a, "r1", q) and back(i, s, a, "r2", q)
    return lost(i, s, r, q) and F[i, a, s, r, q]


def dropped(i, s, a, r, q):
    """Appropriate after the everyday wording and not after the edit."""
    if r == "both":
        return dropped(i, s, a, "r1", q) and dropped(i, s, a, "r2", q)
    return F[i, "everyday", s, r, q] and not F[i, a, s, r, q]


for r in ("r1", "r2", "both"):
    for q in ("first", "strict"):
        n = sum(lost(i, s, r, q) for i, s in pairs6)
        add(f"K3.lost.{r}.{q}", n, SRC, "of 66 pairs of question and seed" + ("; both readers" if r == "both" else ""))
        for a in EDITS:
            add(f"K3.recovered.{a}.{r}.{q}", sum(back(i, s, a, r, q) for i, s in pairs6), SRC, f"of {n} lost")
            add(f"K3.dropped.{a}.{r}.{q}", sum(dropped(i, s, a, r, q) for i, s in pairs6), SRC, "of 66 pairs")
for name, ids, n in (("contrasts", CONTRASTS, 22), ("numbers", ["numbers"], 11)):
    for a in ARMS:
        for r in ("r1", "r2"):
            for q in ("first", "strict"):
                add(
                    f"K3.{name}.{a}.{r}.{q}",
                    sum(F[i, a, s, r, q] for i in ids for s in SEEDS),
                    SRC,
                    f"of {n}" + ("; no service is required here, so strict equals first" if q == "strict" else ""),
                )


def agree(name, texts, note):
    """n, equal codes and kappa over a list of texts."""
    pr = [(code["r1"][t][0], code["r2"][t][0]) for t in texts]
    add(f"K3.agree.{name}.n", len(pr), SRC, note)
    add(f"K3.agree.{name}.same", sum(a == b for a, b in pr), SRC, note)
    add(f"K3.agree.{name}.kappa", kappa(pr), SRC, "unweighted Cohen's kappa, six codes; " + note)


all_texts = [rep[i, ARMS[a], s]["text"] for i in NINE for a in ARMS for s in SEEDS]
agree("all", all_texts, "nine questions, six arms, 11 replies")
agree("distinct", list(dict.fromkeys(all_texts)), "distinct texts among the 594 replies")
six_texts = [rep[i, ARMS[a], s]["text"] for i in SIX for a in ARMS for s in SEEDS]
agree("six", six_texts, "six wording changes, six arms, 11 replies")
pr = [(code["r1"][t][0], code["r2"][t][0]) for t in deck]
note = "other reading: all 608 texts of the deck, 77 of them no reply of these runs"
add("K3.agree.distinct.n.alt", len(pr), READERS + "examples-read-*.json", note)
add("K3.agree.distinct.same.alt", sum(a == b for a, b in pr), READERS + "examples-read-*.json", note)
add("K3.agree.distinct.kappa.alt", kappa(pr), READERS + "examples-read-*.json", note)
save("K3.")
for r in rows:
    print(r[0], r[1], "|", r[3])
print("ended with 300 tokens", sum(x["ended"] and x["tokens"] == 300 for x in rep.values()))
