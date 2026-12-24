"""K2: the added check on the 12 familiar prompts (ADDENDUM.md): one idea written at one token."""

import math
import statistics
import sys

sys.path.insert(0, "/home/user/rec_b3")
from common import MODELS, SHORT, Table, load  # noqa: E402

PROMPTS = load("inputs/calibration.json")["prompts"]


def lev(o: dict) -> float:
    """L = log P(desired answer) - log P(original answer)."""
    return math.log(o["new_p"]) - math.log(o["old_p"])


t = Table("K2")
data: dict[str, list[dict]] = {}
for m in MODELS:
    f = f"raw/51463478926/{SHORT[m]}-local.json"
    d = load(f)
    assert d["complete"] and d["model"]["model"] == m and len(d["rows"]) == 12
    out = []
    for r, (text, old, new, old_ans, new_ans) in zip(d["rows"], PROMPTS):
        o = r["outcomes"]
        assert r["text"] == text and r["donor"] == text.replace(old, new)
        assert sum(a != b for a, b in zip(r["input_ids"], r["donor_ids"])) == 1 and len(r["input_ids"]) == len(
            r["donor_ids"]
        )
        assert max(abs(lev(x) - x["margin"]) for x in o.values()) < 1e-6
        gap = lev(o["donor"]) - lev(o["original"])
        rec = {
            "id": r["id"],
            "gap": gap,
            "text": o["donor"]["first"]["word"] == new_ans,
            "src_first": o["original"]["first"]["word"] == old_ans,
        }
        for v in ("plain", "protected"):
            moved = o[v]["first"]["id"] != o["original"]["first"]["id"]
            rec[v] = {
                "any": moved,
                "desired": moved and o[v]["first"]["word"] == new_ans,
                "change": lev(o[v]) - lev(o["original"]),
                "lead": (o["original"]["first"]["word"], o[v]["first"]["word"]),
            }
        out.append(rec)
    data[m] = out
data["all"] = [r for m in MODELS for r in data[m]]

for m in MODELS + ["all"]:
    f = f"raw/51463478926/{SHORT[m]}-local.json" if m != "all" else "raw/51463478926/*-local.json"
    rows = data[m]
    n = len(rows)
    pos = [r for r in rows if r["gap"] > 0]
    for v in ("plain", "protected"):
        moved = [f"{r['id']} {r[v]['lead'][0]!r}->{r[v]['lead'][1]!r}" for r in rows if r[v]["any"]]
        sh = [r[v]["change"] / r["gap"] for r in pos]
        t.add(
            f"K2.{m}.{v}.any",
            sum(r[v]["any"] for r in rows),
            f,
            f"of {n} prompts, leader differs from the unedited leader: {'; '.join(moved) or 'none'}",
        )
        t.add(
            f"K2.{m}.{v}.desired",
            sum(r[v]["desired"] for r in rows),
            f,
            f"of {n} prompts, new leader is the desired answer (exact token string)",
        )
        t.add(
            f"K2.{m}.{v}.median",
            float(statistics.median(sh)),
            f,
            f"share of the gap closed, {len(pos)} of {n} gaps are positive",
        )
        t.add(
            f"K2.{m}.{v}.mean",
            float(statistics.fmean(sh)),
            f,
            f"share of the gap closed, {len(pos)} of {n} gaps are positive",
        )
        t.add(
            f"K2.{m}.{v}.pooled",
            sum(r[v]["change"] for r in pos) / sum(r["gap"] for r in pos),
            f,
            "sum of changes over sum of gaps, positive gaps",
        )
    t.add(
        f"K2.{m}.text",
        sum(r["text"] for r in rows),
        f,
        f"of {n} prompts, replacing the idea in the text makes the desired answer lead",
    )
t.save()
