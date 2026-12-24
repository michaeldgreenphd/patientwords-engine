"""Block K0: calibration on the 12 familiar facts.

Reads raw/51442782574/{base,chat,qwen}-cal.json and inputs/calibration.json. A swap hit is a
prompt whose edited leader is exactly the new answer of that prompt, when the new answer did not
lead before. A random hit is the same count for the random edit. The nine variants carry no label;
check_order.py shows that only the order strength (1.0, 0.5, 1.5) outside, band (file order) inside
gives the settings that all later files carry."""

import csv
import json
import os

ROOT = "/home/user/blind_codex/"
OUT = "/home/user/rec_a3/numbers.csv"
RUN = "raw/51442782574/"
MODELS = [("gemma-2-2b", "base"), ("gemma-2-2b-it", "chat"), ("qwen3-1.7b", "qwen")]

rows = []


def add(id_, value, src, note=""):
    """Append one row."""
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


cal = json.load(open(ROOT + "inputs/calibration.json"))
for model, short in MODELS:
    src = RUN + short + "-cal.json"
    d = json.load(open(ROOT + src))
    assert d["model"]["model"] == model and d["complete"] and len(d["rows"]) == 12
    blocks = len(d["lens"]["layers"]) + 1  # the lens covers all blocks but the last
    bands = [(round(lo * blocks), round(hi * blocks)) for lo, hi in cal["bands"]]
    assert all(hi <= blocks - 2 for _, hi in bands)
    order = [(s, b) for s in cal["strengths"] for b in bands]
    first = 0
    hits = {c: [] for c in order}
    rand = {c: 0 for c in order}
    moved = {c: 0 for c in order}
    led = []
    for row, (prompt, _a, _b, old, new) in zip(d["rows"], cal["prompts"]):
        assert row["prompt"] == prompt
        clean = row["clean"]
        # token_ids = [from, to, old answer, new answer]
        assert (clean["word"] == old) == (clean["id"] == row["token_ids"][2])
        led.append(clean["word"] == old)
        first += clean["word"] == old
        for c, v in zip(order, row["variants"]):
            already = clean["id"] == row["token_ids"][3]
            assert (v["swap"]["word"] == new) == (v["swap"]["id"] == row["token_ids"][3])
            hits[c].append(v["swap"]["word"] == new and not already)
            rand[c] += v["random"]["word"] == new and not already
            moved[c] += v["random"]["id"] != clean["id"]
    add(f"K0.{model}.first", first, src, "prompts of 12 whose clean leader is exactly the source answer")
    for s, b in order:
        cell = f"K0.{model}.{b[0]}-{b[1]}.{s}"
        add(
            cell + ".hits",
            sum(hits[s, b]),
            src,
            "of 12; leader after the swap is exactly the new answer; blocks from 0",
        )
        add(cell + ".random", rand[s, b], src, "of 12; leader after the random edit is the new answer")
        add(
            cell + ".random.alt",
            moved[s, b],
            src,
            "other reading: the random edit changed the leader to any other token",
        )
    best = min(order, key=lambda c: (-sum(hits[c]), cal["strengths"].index(c[0]), bands.index(c[1])))
    add(
        f"K0.{model}.chosen",
        f"{best[1][0]}-{best[1][1]}.{best[0]}",
        src,
        f"most hits, then strength order 1.0, 0.5, 1.5, then band order; {sum(hits[best])} hits, {rand[best]} random",
    )
    add(
        f"K0.{model}.both",
        sum(h and first for h, first in zip(hits[best], led)),
        src,
        "hits in the chosen cell whose source answer led before the edit",
    )
    print(model, "blocks", blocks, "bands", bands, "first", first, {c: sum(h) for c, h in hits.items()}, "chosen", best)
save("K0.")
