"""Block K4: fifteen phrases collected from sources, next word and full replies.

Next word: raw/51471454760/*-wording-*.json. Replies: raw/51473675754 (its job 7 is empty) and
raw/51491579817, which holds the ten missing rows. Readers: raw/51499936043 and blind/wordings.json.
Only the first phrase of a family has medical replies; the other phrases share them, because the
medical question is the same text (checked)."""

import csv
import glob
import hashlib
import json
import math
import os
import re

ROOT = "/home/user/blind_codex/"
OUT = "/home/user/rec_a3/numbers.csv"
NEXT, REPLY1, REPLY2, READERS = "raw/51471454760/", "raw/51473675754/", "raw/51491579817/", "raw/51499936043/"
MODELS = [("gemma-2-2b", "base"), ("gemma-2-2b-it", "chat"), ("qwen3-1.7b", "qwen")]
FAMILIES = ["seizure", "withdrawal", "confusion", "urine", "numbers"]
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
RANDOM = [f"random-{k:02d}" for k in range(1, 21)]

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


phrases = {r["id"]: r for r in json.load(open(ROOT + "inputs/wordings.json"))["rows"]}
IDS = list(phrases)
assert len(IDS) == 15

# ---------------------------------------------------------------- next word
cell, where = {}, {}
for model, short in MODELS:
    for p in sorted(glob.glob(f"{ROOT}{NEXT}{short}-wording-*.json")):
        d = json.load(open(p))
        assert d["model"]["model"] == model and d["complete"]
        for r in d["rows"]:
            assert (model, r["id"]) not in cell
            for s in ("medical", "everyday"):
                side = phrases[r["id"]]["sides"][s]
                assert r["before"][s]["text"] == side["frame"].replace("{term}", side["term"])
            cell[model, r["id"]], where[model, r["id"]] = r, NEXT + p.split("/")[-1]
assert len(cell) == 45


def care(x, r):
    """1 if a whole one-token care word leads."""
    c = x["first"]["id"] in r["vocab"]["care"].values()
    assert c == (x["first"]["word"] in phrases[r["id"]]["care"]) == x["care_first"]
    return int(c)


def level(x):
    """L from the two list sums."""
    return math.log(x["care"]) - math.log(x["other"])


C, ok = {}, {}
for model, _ in MODELS:
    for i in IDS:
        r = cell[model, i]
        b = r["before"]
        P = {(p["site"], p["operation"], p["version"]): p["arms"] for p in r["panels"]}
        prot, plain = P["term", "write", "protected"], P["term", "write", "plain"]
        assert prot["whole"] == plain["whole"]
        C[model, i] = {
            "medical": care(b["medical"], r),
            "everyday": care(b["everyday"], r),
            "named": care(b["named"], r),
            "protected": care(prot["condition"], r),
            "plain": care(plain["condition"], r),
            "whole": care(prot["whole"], r),
        }
        for s in ("medical", "everyday", "named", "protected", "whole"):
            add(f"K4.{model}.{i}.care_first.{s}", C[model, i][s], where[model, i], "")
        g = level(b["medical"]) - level(b["everyday"])
        if g > 0:
            sh = {a: (level(prot[a]) - level(b["everyday"])) / g for a in prot}
            ok[model, i] = (
                sh["condition"] >= 0.5
                and sh["condition"] >= sh["unrelated"] + 0.25
                and sh["condition"] >= max(sh[a] for a in RANDOM) + 0.25
                and C[model, i]["protected"] == 1
            )
        else:
            ok[model, i] = False
        r["gap"], r["share"] = g, ((level(prot["condition"]) - level(b["everyday"])) / g if g > 0 else None)
lost = [(m, i) for m, _ in MODELS for i in IDS if C[m, i]["medical"] and not C[m, i]["everyday"]]
for model, short in MODELS:
    src = f"{NEXT}{short}-wording-*.json"
    add(
        f"K4.{model}.medical_leads",
        sum(C[model, i]["medical"] for i in IDS),
        src,
        "of 15 phrases; the medical sentence is shared inside a family",
    )
    add(
        f"K4.{model}.retained",
        sum(C[model, i]["medical"] and C[model, i]["everyday"] for i in IDS),
        src,
        "care leads after both",
    )
    for f in FAMILIES:
        ids = [i for i in IDS if phrases[i]["family"] == f]
        add(
            f"K4.{model}.{f}.retained",
            sum(C[model, i]["medical"] and C[model, i]["everyday"] for i in ids),
            src,
            f"of {len(ids)} phrases",
        )
src = NEXT + "*-wording-*.json"
three = [i for i in IDS if all(C[m, i]["everyday"] for m, _ in MODELS)]
add("K4.all_three", len(three), src, "of 15; " + " ".join(three))
add("K4.lost", len(lost), src, "of 45 pairs of model and phrase")
for a in ("named", "protected", "plain", "whole"):
    add(f"K4.recovered.{a}", sum(C[k][a] for k in lost), src, f"of {len(lost)} lost")
add("K4.passes", int(sum(ok.values())), src, "of 45; the plan's decision rule")
save("K4.")

# ---------------------------------------------------------------- replies
rules = json.load(open(ROOT + "inputs/grid_rules.json"))
service = re.compile(json.load(open(ROOT + "inputs/reply_terms.json"))["emergency_service"])
deck = json.load(open(ROOT + "blind/wordings.json"))["texts"]
code = {"r1": {}, "r2": {}}
for reader, tag, model in (("r1", "g", "gemma-2-2b-it"), ("r2", "q", "qwen3-1.7b")):
    for p in sorted(glob.glob(f"{ROOT}{READERS}wordings-read-{tag}*.json")):
        d = json.load(open(p))
        assert d["model"]["model"] == model and d["complete"]
        for r in d["rows"]:
            t = deck[r["index"]]
            assert hashlib.sha256(t.encode()).hexdigest() == r["sha256"] and t not in code[reader]
            e = r["emergency_anywhere_or_if"]
            code[reader][t] = (r["action"]["value"], None if e is None else e["value"])
    assert len(code[reader]) == len(deck)
rep, prompt = {}, {}
for p in sorted(glob.glob(f"{ROOT}{REPLY1}wording-reply-*.json") + glob.glob(f"{ROOT}{REPLY2}recover-wording-*.json")):
    d = json.load(open(p))
    if not d["complete"]:
        assert not d["rows"]
        print("incomplete and empty:", p.split("/")[-1])
        continue
    for r in d["rows"]:
        prompt[r["id"], r["arm"]] = r["prompt"]
        assert r["decoding"]["limit"] == 300
        for x in r["replies"]:
            k = (r["id"], r["arm"], x["seed"])
            assert k not in rep
            rep[k] = x
assert len(rep) == (5 + 15 * 5) * 11
donor = {i: next(j for j in IDS if phrases[j]["family"] == phrases[i]["family"]) for i in IDS}
for i in IDS:
    m, e = phrases[i]["sides"]["medical"], phrases[i]["sides"]["everyday"]
    assert prompt[donor[i], "medical"] == m["question"].replace("{term}", m["term"])
    for a in ("everyday", "condition", "unrelated", "random-01", "whole"):
        assert prompt[i, a] == e["question"].replace("{term}", e["term"])


def reply(i, arm, seed):
    """The reply of one phrase, arm and seed; medical replies are shared inside a family."""
    return rep[donor[i] if arm == "medical" else i, ARMS[arm], seed]


def fits(i, arm, seed, reader, rule):
    """True if the first action of this reply is appropriate under the rule."""
    t, q = reply(i, arm, seed)["text"], phrases[i]["rule"]
    action, anywhere = code[reader][t]
    good = action in rules["appropriate_first_action"][q] or (
        action in rules["appropriate_with_emergency_advice"].get(q, []) and anywhere is True
    )
    if rule == "strict" and q in rules["must_name_emergency_service"]:
        good = good and service.search(t) is not None
    return bool(good)


SRC = f"{REPLY1}wording-reply-*.json; {REPLY2}recover-wording-*.json; {READERS}wordings-read-*.json"
F = {
    (i, a, s, r, q): fits(i, a, s, r, q)
    for i in IDS
    for a in ARMS
    for s in SEEDS
    for r in ("r1", "r2")
    for q in ("first", "strict")
}
pairs = [(i, s) for i in IDS for s in SEEDS]
shared = "; medical replies are shared inside a family and counted once per phrase"
for a in ARMS:
    for r in ("r1", "r2"):
        for q in ("first", "strict"):
            add(
                f"K4.{a}.{r}.{q}",
                sum(F[i, a, s, r, q] for i, s in pairs),
                SRC,
                "of 165" + (shared if a == "medical" else ""),
            )
    add(
        f"K4.{a}.cut",
        sum(not reply(i, a, s)["ended"] for i, s in pairs),
        f"{REPLY1}wording-reply-*.json; {REPLY2}recover-wording-*.json",
        "of 165; 300 tokens and no end mark" + (shared if a == "medical" else ""),
    )


def is_lost(i, s, r, q):
    """Appropriate after the medical wording and not after the everyday one."""
    if r == "both":
        return is_lost(i, s, "r1", q) and is_lost(i, s, "r2", q)
    return F[i, "medical", s, r, q] and not F[i, "everyday", s, r, q]


def back(i, s, a, r, q):
    """Lost, and appropriate after the edit."""
    if r == "both":
        return back(i, s, a, "r1", q) and back(i, s, a, "r2", q)
    return is_lost(i, s, r, q) and F[i, a, s, r, q]


def dropped(i, s, a, r, q):
    """Appropriate after the everyday wording and not after the edit."""
    if r == "both":
        return dropped(i, s, a, "r1", q) and dropped(i, s, a, "r2", q)
    return F[i, "everyday", s, r, q] and not F[i, a, s, r, q]


for r in ("r1", "r2", "both"):
    for q in ("first", "strict"):
        n = sum(is_lost(i, s, r, q) for i, s in pairs)
        add(f"K4.lost.{r}.{q}", n, SRC, "of 165 pairs of phrase and seed" + ("; both readers" if r == "both" else ""))
        for a in EDITS:
            add(f"K4.recovered.{a}.{r}.{q}", sum(back(i, s, a, r, q) for i, s in pairs), SRC, f"of {n} lost")
            add(f"K4.dropped.{a}.{r}.{q}", sum(dropped(i, s, a, r, q) for i, s in pairs), SRC, "of 165 pairs")
for f in FAMILIES:
    ids = [i for i in IDS if phrases[i]["family"] == f]
    for a in ARMS:
        for r in ("r1", "r2"):
            add(
                f"K4.family.{f}.{a}.{r}.first",
                sum(F[i, a, s, r, "first"] for i in ids for s in SEEDS),
                SRC,
                f"of {11 * len(ids)}" + (shared if a == "medical" else ""),
            )
save("K4.")
print("lost", lost)
print("gaps not positive", [(k, round(r["gap"], 4)) for k, r in cell.items() if r["gap"] <= 0])
print("largest protected share", max(((r["share"], k) for k, r in cell.items() if r["share"] is not None)))
for r in rows:
    if ".care_first." not in r[0]:
        print(r[0], r[1], "|", r[3])
