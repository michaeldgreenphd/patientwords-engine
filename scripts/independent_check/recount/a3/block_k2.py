"""Block K2: the added check on the 12 prompts (ADDENDUM.md).

Reads raw/51463478926/{base,chat,qwen}-local.json. L = log p(desired answer) - log p(original
answer); gap = L(donor) - L(original); share = (L(write) - L(original)) / gap for positive gaps.
Pooled = summed changes / summed gaps over positive gaps. The logs are taken from the stored
logit difference `margin`, which agrees with the two stored probabilities to rounding."""

import csv
import json
import math
import os
import statistics

ROOT = "/home/user/blind_codex/"
OUT = "/home/user/rec_a3/numbers.csv"
RUN = "raw/51463478926/"
MODELS = [("gemma-2-2b", "base"), ("gemma-2-2b-it", "chat"), ("qwen3-1.7b", "qwen")]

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


cal = json.load(open(ROOT + "inputs/calibration.json"))["prompts"]
table = []
worst = 0.0
for model, short in MODELS:
    src = RUN + short + "-local.json"
    d = json.load(open(ROOT + src))
    assert d["model"]["model"] == model and d["complete"] and len(d["rows"]) == 12
    for k, (row, (prompt, a, b, old, new)) in enumerate(zip(d["rows"], cal), 1):
        assert row["id"] == f"{k:02d}" and row["text"] == prompt and row["donor"] == prompt.replace(a, b)
        o = row["outcomes"]
        old_id, new_id = row["token_ids"][2:]
        for x in o.values():
            worst = max(worst, abs(math.log(x["new_p"]) - math.log(x["old_p"]) - x["margin"]))
            assert (x["first"]["word"] == new) == (x["first"]["id"] == new_id)
            assert (x["first"]["word"] == old) == (x["first"]["id"] == old_id)
        table.append(
            {
                "model": model,
                "prompt": prompt,
                "gap": o["donor"]["margin"] - o["original"]["margin"],
                "text": o["donor"]["first"]["id"] == new_id,
                "led": o["original"]["first"]["id"] == old_id,
                **{
                    v: {
                        "any": o[v]["first"]["id"] != o["original"]["first"]["id"],
                        "desired": o[v]["first"]["id"] == new_id and o["original"]["first"]["id"] != new_id,
                        "change": o[v]["margin"] - o["original"]["margin"],
                        "word": o[v]["first"]["word"],
                    }
                    for v in ("plain", "protected")
                },
            }
        )
print("largest difference between margin and the two logs", worst)
for name in [m for m, _ in MODELS] + ["all"]:
    t = [x for x in table if name in (x["model"], "all")]
    src = RUN + (dict(MODELS)[name] if name != "all" else "*") + "-local.json"
    pos = [x for x in t if x["gap"] > 0]
    for v in ("plain", "protected"):
        s = [x[v]["change"] / x["gap"] for x in pos]
        key = f"K2.{name}.{v}"
        add(
            key + ".any",
            sum(x[v]["any"] for x in t),
            src,
            f"of {len(t)}; leader differs from the leader without an edit",
        )
        add(
            key + ".desired",
            sum(x[v]["desired"] for x in t),
            src,
            f"of {len(t)}; new leader is exactly the desired answer",
        )
        add(key + ".median", float(statistics.median(s)), src, f"over {len(pos)} positive gaps of {len(t)}")
        add(key + ".mean", math.fsum(s) / len(s), src, f"over {len(pos)} positive gaps of {len(t)}")
        add(
            key + ".pooled",
            math.fsum(x[v]["change"] for x in pos) / math.fsum(x["gap"] for x in pos),
            src,
            "summed changes / summed gaps",
        )
    add(
        f"K2.{name}.text",
        sum(x["text"] for x in t),
        src,
        f"of {len(t)}; the donor text's leader is exactly the desired answer",
    )
save("K2.")
for x in table:
    if x["plain"]["any"] or x["protected"]["any"]:
        print(
            x["model"],
            "|",
            x["prompt"],
            "| plain",
            x["plain"]["word"],
            "| protected",
            x["protected"]["word"],
            "| source led",
            x["led"],
        )
for r in rows:
    print(r[0], r[1])
