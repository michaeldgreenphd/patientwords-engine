"""Block D: attribution graphs, signs of named pushes, and the term features that get a name."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EXAMPLES, INP, RAW, RDR, SIX, Table, load  # noqa: E402

T = Table("D")
TWO = ["medical", "everyday"]
graphs = {(e, s): load(f"{RAW}graph-{e}-{s}.json") for e in EXAMPLES for s in TWO}
answers = load(INP + "feature_answers.json")["answers"]
named = load(RDR + "features.json")["features"]


def transcoder(layer0, feature):
    """Name of a graph feature in readers/features.json (layers from 0)."""
    return f"{layer0}-gemmascope-transcoder-16k/{feature}"


# ---- shares, differences, pushes -------------------------------------------------------------
for e in EXAMPLES:
    for s in TWO:
        g, src = graphs[e, s], f"raw/graph-{e}-{s}.json"
        T.add(
            f"D.{e}.{s}.error_share",
            float(g["error_share_of_total_push"]),
            src,
            "saved value error_share_of_total_push; own recomputation is not possible: the file keeps "
            f"{len(g['features'])} of {g['included']} feature pushes and only sums of the error pushes by position",
        )
        T.add(
            f"D.{e}.{s}.difference",
            float(g["logit_difference"]),
            src,
            f"target:{g['target']} (first care word minus first other word)",
        )
        T.add(
            f"D.{e}.{s}.features_push",
            float(g["signed"]["features_direct"]),
            src,
            "saved value signed.features_direct: signed direct push of all features; "
            "the signed total push of all features is not saved",
        )
heavy = [e for e in SIX if any(graphs[e, s]["error_share_of_total_push"] > 0.5 for s in TWO)]
T.add("D.heavy", len(heavy), "raw/graph-*.json", "share above 0.5 in at least one graph: " + ", ".join(heavy))

# ---- signs of the named pushes ---------------------------------------------------------------
rows = []
for e in SIX:
    for s in TWO:
        feats = sorted(graphs[e, s]["features"], key=lambda f: -abs(f[5]))
        for rank, f in enumerate(feats[:6], 1):
            key = f"{f[0] + 1}/{f[2]}"
            side = answers[e].get(key)
            label = named.get(transcoder(f[0], f[2]), {}).get("label")
            if side is None:
                continue
            if label is None:
                print("answer without an agreed name:", e, s, key)
                continue
            agree = f[5] > 0 if side == "care word" else f[5] < 0
            rows.append(
                {
                    "e": e,
                    "s": s,
                    "rank": rank,
                    "layer": f[0] + 1,
                    "pos": f[1],
                    "key": key,
                    "side": side,
                    "push": f[5],
                    "agree": agree,
                    "label": label,
                }
            )
SRC = "raw/graph-*.json; inputs/feature_answers.json; readers/features.json"
for part, test in [("early", lambda r: r["layer"] <= 24), ("late", lambda r: r["layer"] >= 25)]:
    mine = [r for r in rows if test(r)]
    listed = "; ".join(f"{r['e']}/{r['s']} {r['key']} {r['side']} {r['push']:+.4f}" for r in mine)
    T.add(
        f"D.signs.{part}",
        len(mine),
        SRC,
        "a push = one feature at one position, so a feature at two positions counts twice: " + listed,
    )
    T.add(
        f"D.signs.{part}_agree",
        sum(r["agree"] for r in mine),
        SRC,
        "not agreeing: " + ("; ".join(f"{r['e']}/{r['s']} {r['key']}" for r in mine if not r["agree"]) or "none"),
    )
    names = sorted({r["key"] for r in mine}, key=lambda k: [int(x) for x in k.split("/")])
    T.add(
        f"D.signs.{part}_names",
        len(names),
        SRC,
        "different features: "
        + "; ".join(f"{k} = {named[transcoder(int(k.split('/')[0]) - 1, k.split('/')[1])]['label']}" for k in names),
    )
    once = {(r["e"], r["s"], r["key"]): r["agree"] for r in mine}
    if len(once) != len(mine):
        T.add(f"D.signs.{part}.alt", len(once), SRC, "other reading: each feature once per graph")
        T.add(f"D.signs.{part}_agree.alt", sum(once.values()), SRC, "other reading: each feature once per graph")

# ---- features at the term --------------------------------------------------------------------
inside = {}
for name in ["inside-a-features", "inside-b-features"]:
    for e, v in load(f"{RAW}{name}.json")["examples"].items():
        inside[e] = (name, v)


def picks(e, i, tie):
    """First six features of one wording (i = 0 medical, 1 everyday) by the rule of RULES.md.

    Layers 6 to 20; active for this wording and not for the other one; ordered by the activation
    divided by the strongest activation of this wording at the term in the same layer.
    tie: how features with the same ratio are ordered ('activation' or 'layer').
    """
    out = []
    for layer in range(6, 21):
        feats = inside[e][1][str(layer - 1)]["term"]["features"]
        strongest = max(a[i] for a in feats.values())
        for f, a in feats.items():
            if a[i] > 0 and a[1 - i] <= 0:
                out.append((a[i] / strongest, a[i], layer, int(f)))
    out.sort(key=lambda c: (-c[0], -c[1]) if tie == "activation" else (-c[0], c[2]))
    return [f"{layer - 1}-gemmascope-res-16k/{f}" for _, _, layer, f in out[:6]]


for tie, end in [("activation", ""), ("layer", ".alt")]:
    six = {k for e in SIX for i in (0, 1) for k in picks(e, i, tie)}
    ten = {k for e in EXAMPLES for i in (0, 1) for k in picks(e, i, tie)}
    saved = {k for k in named if "-res-" in k}
    print(
        tie,
        "six flips:",
        len(six),
        "ten examples:",
        len(ten),
        "equal to the named list:",
        ten == saved,
        "without a name entry:",
        len(ten - saved),
    )
    form = [k for k in six if k in named and all(named[k]["only_a_word_form"])]
    how = (
        "ratios of 1.0 (strongest feature of its layer) are tied; ties ordered by the activation, which gives "
        "exactly the 117 dictionary features that the readers named for the ten examples"
        if tie == "activation"
        else "other reading: ties ordered by layer, lowest first"
    )
    T.add("D.term_features" + end, len(six), "raw/inside-*-features.json", how)
    T.add(
        "D.form_features" + end,
        len(form),
        "readers/features.json",
        "both readers: only_a_word_form true"
        + ("" if tie == "activation" else f"; {len(six - saved)} of the picked features have no reader entry"),
    )
T.save()
