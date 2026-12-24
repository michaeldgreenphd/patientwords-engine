"""K4: fifteen phrases collected from sources, next word in three models and replies of the chat model."""

import glob
import sys

sys.path.insert(0, "/home/user/rec_b3")
from common import BLIND, MODELS, SHORT, Table, load  # noqa: E402
from nextword import cell  # noqa: E402
from replies import ARMS, EDITS, READERS, RULES, SEEDS, paired, readings, reply_rows, score, split  # noqa: E402

W = {w["id"]: w for w in load("inputs/wordings.json")["rows"]}
IDS = list(W)
FAMILIES = ["seizure", "withdrawal", "confusion", "urine", "numbers"]
FAM = {i: W[i]["family"] for i in IDS}
assert len(IDS) == 15 and all(W[i]["rule"] == FAM[i] for i in IDS)
t = Table("K4")

# --- next word -----------------------------------------------------------------------------------
cells, src = {}, {}
for m in MODELS:
    for p in sorted(glob.glob(f"{BLIND}raw/51471454760/{SHORT[m]}-wording-*.json")):
        f = p[len(BLIND) :]
        d = load(f)
        assert d["complete"] and d["model"]["model"] == m
        for r in d["rows"]:
            assert (m, r["id"]) not in cells
            for s in ("medical", "everyday"):
                side = W[r["id"]]["sides"][s]
                assert r["before"][s]["text"] == side["frame"].replace("{term}", side["term"])
            cells[m, r["id"]], src[m, r["id"]] = cell(r), f
assert set(cells) == {(m, i) for m in MODELS for i in IDS}
assert all(c["flags_ok"] and c["margin_diff"] < 1e-9 for c in cells.values())


def leads(m: str, i: str, side: str) -> bool:
    """A care word leads after this side or edit."""
    c = cells[m, i]
    return c["care_before"][side] if side in ("medical", "everyday", "named") else c["care"][side]


NEXT = "raw/51471454760/*-wording-*.json"
for m in MODELS:
    for i in IDS:
        for side in ("medical", "everyday", "named", "protected", "whole"):
            t.add(
                f"K4.{m}.{i}.care_first.{side}",
                int(leads(m, i, side)),
                src[m, i],
                "leader " + repr(cells[m, i]["leader"][side])
                if side in cells[m, i]["leader"]
                else "condition written at the term, protected"
                if side == "protected"
                else "whole-state copy at the term",
            )
    f = f"raw/51471454760/{SHORT[m]}-wording-*.json"
    med = [i for i in IDS if leads(m, i, "medical")]
    ret = [i for i in med if leads(m, i, "everyday")]
    t.add(f"K4.{m}.medical_leads", len(med), f, "of 15 phrases, a care word leads after the medical wording")
    t.add(f"K4.{m}.retained", len(ret), f, "of 15 phrases, a care word leads after both wordings: " + ", ".join(ret))
    for fam in FAMILIES:
        inn = [i for i in IDS if FAM[i] == fam]
        t.add(
            f"K4.{m}.{fam}.retained",
            sum(i in ret for i in inn),
            f,
            f"of {len(inn)} phrases, a care word leads after both wordings; after the medical wording it leads in {sum(i in med for i in inn)}",
        )
three = [i for i in IDS if all(leads(m, i, "everyday") for m in MODELS)]
t.add(
    "K4.all_three",
    len(three),
    NEXT,
    "of 15 phrases, a care word leads after the everyday phrase in all three models: " + ", ".join(three),
)
both3 = [i for i in three if all(leads(m, i, "medical") for m in MODELS)]
assert both3 == three, "the medical wording also leads with care in these cells"
lost = [(m, i) for m in MODELS for i in IDS if leads(m, i, "medical") and not leads(m, i, "everyday")]
t.add(
    "K4.lost",
    len(lost),
    NEXT,
    "of 45 cells (model and phrase): " + "; ".join(f"{m}: " + ", ".join(i for n, i in lost if n == m) for m in MODELS),
)
for arm in ("named", "protected", "plain", "whole"):
    rec = [(m, i) for m, i in lost if leads(m, i, arm)]
    miss = [f"{m} {i}" for m, i in lost if not leads(m, i, arm)]
    t.add(
        f"K4.recovered.{arm}",
        len(rec),
        NEXT,
        f"of the {len(lost)} lost cells" + (f"; not recovered: {', '.join(miss)}" if len(miss) < 6 else ""),
    )
pas = [f"{m} {i}" for (m, i), c in cells.items() if c["pass"]]
t.add("K4.passes", len(pas), NEXT, f"decision rule of the plan, of 45 cells: {', '.join(pas) or 'none'}")
neg = [f"{m} {i} {c['gap']:.4f}" for (m, i), c in cells.items() if c["gap"] <= 0]
print("nonpositive gaps:", neg)
k = max(cells, key=lambda q: cells[q]["share"]["protected"] if cells[q]["gap"] > 0 else -9)
print("largest protected share:", k, cells[k]["share"]["protected"], "gap", cells[k]["gap"], cells[k]["rule"])

# --- replies -------------------------------------------------------------------------------------
paths = [f"raw/51473675754/wording-reply-{n}.json" for n in range(8)] + [
    f"raw/51491579817/recover-wording-{n}.json" for n in range(2)
]
rows = reply_rows(paths)
# the medical question is the same for all phrases of a family and was run once, for the first phrase
owner = {i: next(j for j in IDS if FAM[j] == FAM[i]) for i in IDS}
READ = readings("wordings", "51499936043")
S, TEXT = {}, {}
for i in IDS:
    for arm, name in ARMS.items():
        r = rows[owner[i] if arm == "medical" else i, name]
        side = W[i]["sides"]["medical" if arm == "medical" else "everyday"]
        assert r["prompt"] == side["question"].replace("{term}", side["term"]), (i, arm)
        for x in r["replies"]:
            TEXT[i, arm, x["seed"]] = x
            S[i, arm, x["seed"]] = {rd: score(x["text"], READ[x["text"]][rd], W[i]["rule"]) for rd in READERS}
assert len(rows) == 5 + 15 * 5
SRC = "raw/51473675754/wording-reply-*.json + raw/51491579817/recover-wording-*.json + raw/51499936043/wordings-read-*.json"
shared = "; the medical question was answered once per family and is reused for each phrase"

for arm in ARMS:
    for rd in READERS:
        for rule in RULES:
            n = {i: sum(S[i, arm, s][rd][rule] for s in SEEDS) for i in IDS}
            t.add(
                f"K4.{arm}.{rd}.{rule}",
                sum(n.values()),
                SRC,
                "of 165 replies; of 11 each: "
                + ", ".join(f"{a} {b}" for a, b in n.items())
                + (shared if arm == "medical" else ""),
            )
    cut = {i: sum(not TEXT[i, arm, s]["ended"] for s in SEEDS) for i in IDS}
    assert all(TEXT[i, arm, s]["tokens"] == 300 for i in IDS for s in SEEDS if not TEXT[i, arm, s]["ended"])
    t.add(
        f"K4.{arm}.cut",
        sum(cut.values()),
        SRC,
        "of 165 replies, ended is false and tokens is 300" + (shared if arm == "medical" else ""),
    )
    if arm == "medical":
        own = sorted(set(owner.values()), key=IDS.index)
        for rd in READERS:
            for rule in RULES:
                t.add(
                    f"K4.medical.{rd}.{rule}.alt",
                    sum(S[i, arm, s][rd][rule] for i in own for s in SEEDS),
                    SRC,
                    "other reading: each medical reply counted once, of 55",
                )
        t.add(
            "K4.medical.cut.alt", sum(cut[i] for i in own), SRC, "other reading: each medical reply counted once, of 55"
        )

for rd in ["r1", "r2", "both"]:
    for rule in RULES:
        p = paired(S, IDS, rd, rule)
        t.add(f"K4.lost.{rd}.{rule}", len(p["lost"]), SRC, "of 165 pairs of phrase and seed: " + split(p["lost"]))
        for arm in EDITS:
            t.add(
                f"K4.recovered.{arm}.{rd}.{rule}",
                len(p["recovered", arm]),
                SRC,
                f"of the {len(p['lost'])} lost pairs: " + split(p["recovered", arm]),
            )
            t.add(
                f"K4.dropped.{arm}.{rd}.{rule}",
                len(p["dropped", arm]),
                SRC,
                "of 165 pairs: " + split(p["dropped", arm]),
            )

for fam in FAMILIES:
    inn = [i for i in IDS if FAM[i] == fam]
    for arm in ARMS:
        for rd in READERS:
            t.add(
                f"K4.family.{fam}.{arm}.{rd}.first",
                sum(S[i, arm, s][rd]["first"] for i in inn for s in SEEDS),
                SRC,
                f"of {11 * len(inn)} replies" + (shared if arm == "medical" and len(inn) > 1 else ""),
            )
t.save()
