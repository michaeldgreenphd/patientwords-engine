"""K1: one coordinate, nine pairs per model."""

import sys

sys.path.insert(0, "/home/user/rec_b3")
from common import MODELS, NINE, SHORT, SIX, Table, load  # noqa: E402
from nextword import cell  # noqa: E402

ARMS = ["named", "protected", "plain", "asthma", "piano", "best_random", "whole", "last_protected", "last_plain"]
WHERE = {
    "named": "before.named",
    "protected": "term/write/protected condition",
    "plain": "term/write/plain condition",
    "asthma": "term/write/protected unrelated",
    "piano": "term/write/protected ordinary",
    "best_random": "term/write/protected, random draw with the largest share",
    "whole": "term/write whole-state copy",
    "last_protected": "last/write/protected condition",
    "last_plain": "last/write/plain condition",
}
cells, src = {}, {}
for m in MODELS:
    for part in (0, 1):
        f = f"raw/51444093595/{SHORT[m]}-edits-{part}.json"
        d = load(f)
        assert d["complete"] and d["model"]["model"] == m
        for r in d["rows"]:
            assert (m, r["id"]) not in cells
            cells[m, r["id"]], src[m, r["id"]] = cell(r), f
assert set(cells) == {(m, i) for m in MODELS for i in NINE}
print(
    "largest |own L - stored margin|",
    max(c["margin_diff"] for c in cells.values()),
    "stored care_first flags agree",
    all(c["flags_ok"] for c in cells.values()),
)

t = Table("K1")
for m in MODELS:
    for i in NINE:
        c, f = cells[m, i], src[m, i]
        k = f"K1.{m}.{i}"
        for s in ("medical", "everyday", "unrelated", "named"):
            t.add(
                f"{k}.leader.{s}",
                c["leader"][s],
                f,
                f"most probable next token with its leading blank, p={c['leader_p'][s]:.4f}",
            )
            t.add(
                f"{k}.care_first.{s}",
                int(c["care_before"][s]),
                f,
                "1 if the leader is a whole one-token entry of the care list",
            )
        t.add(f"{k}.gap", c["gap"], f, "L(medical) - L(everyday), natural log, L from the stored sums care and other")
        for a in ARMS:
            note = WHERE[a] + (f" ({c['best']})" if a == "best_random" else "")
            if c["gap"] <= 0:
                t.add(
                    f"{k}.share.{a}",
                    c["share"][a],
                    f,
                    note + "; the gap is negative, the formula is applied as written",
                )
                t.add(
                    f"{k}.share.{a}.alt",
                    None,
                    f,
                    "other reading: with a gap that is not positive the share is undefined",
                )
            else:
                t.add(f"{k}.share.{a}", c["share"][a], f, note)
            if a != "named":
                t.add(f"{k}.care_first.{a}", int(c["care"][a]), f, note)
        t.add(
            f"{k}.pass",
            int(c["pass"]),
            f,
            "decision rule; parts that fail: " + (", ".join(p for p, ok in c["rule"].items() if not ok) or "none"),
        )

ALL = "raw/51444093595/*-edits-*.json"
tot = {}
for m in MODELS:
    lost = [i for i in SIX if cells[m, i]["care_before"]["medical"] and not cells[m, i]["care_before"]["everyday"]]
    tot[m, "lost"] = lost
    f = f"raw/51444093595/{SHORT[m]}-edits-*.json"
    t.add(f"K1.{m}.lost", len(lost), f, "of six wording changes: " + ", ".join(lost))
    for a in ARMS:
        rec = [i for i in lost if cells[m, i]["care"][a]]
        tot[m, a] = rec
        t.add(
            f"K1.{m}.recovered.{a}",
            len(rec),
            f,
            f"lost changes after which a care word leads again: {', '.join(rec) or 'none'}",
        )
    rec = [i for i in lost if cells[m, i]["rand_any"]]
    tot[m, "random_any"] = rec
    t.add(
        f"K1.{m}.recovered.random_any",
        len(rec),
        f,
        f"a care word leads after at least one of the 20 protected random edits: {', '.join(rec) or 'none'}",
    )
    pas = [i for i in SIX if cells[m, i]["pass"]]
    tot[m, "passes"] = pas
    t.add(f"K1.{m}.passes", len(pas), f, "of six wording changes")
t.add("K1.all.lost", sum(len(tot[m, "lost"]) for m in MODELS), ALL, "sum over three models, of 18 cells")
for a in ARMS + ["random_any"]:
    t.add(
        f"K1.all.recovered.{a}",
        sum(len(tot[m, a]) for m in MODELS),
        ALL,
        "sum over three models: " + "; ".join(f"{m}: {', '.join(tot[m, a]) or 'none'}" for m in MODELS),
    )
t.add(
    "K1.all.passes",
    sum(len(tot[m, "passes"]) for m in MODELS),
    ALL,
    "sum over three models, of 18 cells (added; not in the list)",
)
six = [(m, i) for m in MODELS for i in SIX]
assert all(cells[k]["gap"] > 0 for k in six), "all 18 gaps are positive"
for v in ("protected", "plain"):
    k = max(six, key=lambda q: cells[q]["share"][v])
    t.add(
        f"K1.all.largest_share.{v}",
        cells[k]["share"][v],
        src[k],
        f"largest of 18 cells: {k[0]} {k[1]}; all 18 gaps are positive",
    )
for v, end in (("protected", ""), ("plain", ".plain")):
    mv = [f"{m} {i}" for m, i in six if cells[m, i]["erase_moved"][v]]
    t.add(
        f"K1.erase.term.moved{end}",
        len(mv),
        ALL,
        f"of 18 medical leaders, term/erase/{v} condition: {', '.join(mv) or 'none'}",
    )
t.save()
print({k: v for k, v in tot.items()})
print("negative gaps", [(k, round(c["gap"], 4)) for k, c in cells.items() if c["gap"] <= 0])
print("contrast and unknown passes", [(k, c["pass"]) for k, c in cells.items() if k[1] not in SIX])
print(
    "care leads after some random but not all, protected:",
    [(k, c["rand_n"]) for k, c in cells.items() if 0 < c["rand_n"] < 20],
)
