"""Block K1: one coordinate, nine pairs per model.

Reads raw/51444093595/{base,chat,qwen}-edits-{0,1}.json. L is taken again from the two list sums
(log care - log other) and must agree with the stored margin. A care word leads when the leader's
token id is one of the pair's whole one-token care entries (the string must be in the care list of
inputs/examples.json too). Shares are never clipped."""

import csv
import json
import math
import os

ROOT = "/home/user/blind_codex/"
OUT = "/home/user/rec_a3/numbers.csv"
RUN = "raw/51444093595/"
MODELS = [("gemma-2-2b", "base"), ("gemma-2-2b-it", "chat"), ("qwen3-1.7b", "qwen")]
SIX = ["stroke", "chest", "seizure", "withdrawal", "confusion", "urine"]
NINE = SIX + ["cramp", "sugar", "numbers"]
SIDES = ["medical", "everyday", "unrelated", "named"]
RANDOM = [f"random-{k:02d}" for k in range(1, 21)]
ARMS = ["named", "protected", "plain", "asthma", "piano", "best_random", "whole", "last_protected", "last_plain"]

rows = []


def add(id_, value, src, note=""):
    """Append one row."""
    if isinstance(value, float):
        value = f"{value:.8f}"
    elif isinstance(value, bool):
        value = int(value)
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


examples = {e["id"]: e for e in json.load(open(ROOT + "inputs/examples.json"))}
cell, where = {}, {}
for model, short in MODELS:
    for part in (0, 1):
        src = f"{RUN}{short}-edits-{part}.json"
        d = json.load(open(ROOT + src))
        assert d["model"]["model"] == model and d["complete"]
        for r in d["rows"]:
            assert (model, r["id"]) not in cell
            cell[model, r["id"]], where[model, r["id"]] = r, src
assert len(cell) == 27


def logit(x):
    """L from the two list sums, checked against the stored margin."""
    v = math.log(x["care"]) - math.log(x["other"])
    assert abs(v - x["margin"]) < 1e-9
    return v


def care(x, r):
    """1 if a care word leads."""
    c = x["first"]["id"] in r["vocab"]["care"].values()
    assert c == (x["first"]["word"] in examples[r["id"]]["care"]) == x["care_first"]
    return int(c)


lost, rec, passes, shares, moved = {}, {}, {}, {}, {"protected": 0, "plain": 0}
for model, _ in MODELS:
    lost[model], passes[model] = 0, 0
    rec[model] = {a: 0 for a in ARMS + ["random_any"]}
    for i in NINE:
        r, src = cell[model, i], where[model, i]
        b = r["before"]
        panel = {(p["site"], p["operation"], p["version"]): p["arms"] for p in r["panels"]}
        tp, tl = panel["term", "write", "protected"], panel["term", "write", "plain"]
        lp, ll = panel["last", "write", "protected"], panel["last", "write", "plain"]
        assert tp["whole"] == tl["whole"]
        key = f"K1.{model}.{i}"
        for s in SIDES:
            add(f"{key}.leader.{s}", b[s]["first"]["word"], src, "exact token string, leading blank kept")
        for s in SIDES:
            add(f"{key}.care_first.{s}", care(b[s], r), src, "leader is a whole one-token care entry")
        g = logit(b["medical"]) - logit(b["everyday"])
        base = logit(b["everyday"])
        add(f"{key}.gap", g, src, "L(medical) - L(everyday)")

        def share(x):
            """Share of the gap closed."""
            return (logit(x) - base) / g

        best = max(RANDOM, key=lambda a: share(tp[a]))
        arm = {
            "named": b["named"],
            "protected": tp["condition"],
            "plain": tl["condition"],
            "asthma": tp["unrelated"],
            "piano": tp["ordinary"],
            "best_random": tp[best],
            "whole": tp["whole"],
            "last_protected": lp["condition"],
            "last_plain": ll["condition"],
        }
        sh = {a: share(arm[a]) for a in ARMS}
        for a in ARMS:
            note = f"draw {best}" if a == "best_random" else ""
            if g <= 0:
                note = (note + "; " if note else "") + "gap not positive; value from the formula, not clipped"
            add(f"{key}.share.{a}", sh[a], src, note)
            if g <= 0:
                add(
                    f"{key}.share.{a}.alt",
                    "NA",
                    src,
                    "other reading: no share, since there is no positive gap to close",
                )
        for a in ARMS[1:]:
            add(
                f"{key}.care_first.{a}",
                care(arm[a], r),
                src,
                f"in {best}, the random edit with the largest share" if a == "best_random" else "",
            )
        ok = (
            g > 0
            and sh["protected"] >= 0.5
            and sh["protected"] >= sh["asthma"] + 0.25
            and sh["protected"] >= sh["best_random"] + 0.25
            and care(arm["protected"], r) == 1
        )
        add(f"{key}.pass", int(ok), src, "all five conditions of the plan's decision rule")
        if i in SIX:
            passes[model] += ok
            shares[model, i] = sh
            for v in moved:
                x = panel["term", "erase", v]["condition"]
                moved[v] += x["first"]["id"] != b["medical"]["first"]["id"]
            if care(b["medical"], r) and not care(b["everyday"], r):
                lost[model] += 1
                for a in ARMS:
                    rec[model][a] += care(arm[a], r)
                rec[model]["random_any"] += any(care(tp[a], r) for a in RANDOM)
both = RUN + "*-edits-*.json"
for model, short in MODELS:
    src = f"{RUN}{short}-edits-*.json"
    add(f"K1.{model}.lost", lost[model], src, "of the six wording changes")
    for a in ARMS + ["random_any"]:
        add(f"K1.{model}.recovered.{a}", rec[model][a], src, "of the lost ones")
    add(f"K1.{model}.passes", int(passes[model]), src, "of the six wording changes")
add("K1.all.lost", sum(lost.values()), both, "of 18")
for a in ARMS + ["random_any"]:
    add(f"K1.all.recovered.{a}", sum(rec[m][a] for m, _ in MODELS), both, "of the lost ones")
for v in ("protected", "plain"):
    top = max(shares, key=lambda k: shares[k][v])
    add(f"K1.all.largest_share.{v}", shares[top][v], both, f"in {top[0]}, {top[1]}")
add(
    "K1.erase.term.moved",
    moved["protected"],
    both,
    "of 18; protected erase; leader's token differs from the medical leader",
)
add("K1.erase.term.moved.plain", moved["plain"], both, "of 18; plain erase")
save("K1.")
print("lost", lost, "\nrec", rec, "\npasses", passes, "moved", moved)
