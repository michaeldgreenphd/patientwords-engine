"""Block D: attribution graphs and the named features. Raw layers count from 0; here raw + 1."""

import sys

sys.path.insert(0, "/home/user/rec_b")
from common import Rows, SIX, TEN, load  # noqa: E402

R = Rows("D")
PART = {
    "urine": "a",
    "confusion": "a",
    "seizure": "a",
    "withdrawal": "a",
    "chest": "a",
    "stroke": "b",
    "numbers": "b",
    "access": "b",
    "cramp": "b",
    "sugar": "b",
}
G = {(e, s): load(f"raw/graph-{e}-{s}.json") for e in TEN for s in ("medical", "everyday")}

# ---- error share, logit difference, push of the features
for e in TEN:
    for s in ("medical", "everyday"):
        g = G[e, s]
        src = f"raw/graph-{e}-{s}.json"
        tok = sum(abs(x) for x in g["token_push"])
        err = sum(abs(x) for x in g["error_push_by_position"])
        sg = g["signed"]
        assert abs(sum(g["token_push"]) - sg["tokens_total"]) < 0.01
        assert abs(sum(g["error_push_by_position"]) - sg["errors_total"]) < 0.01
        R.add(
            f"D.{e}.{s}.error_share",
            g["error_share_of_total_push"],
            src,
            "as saved (error_share_of_total_push); cannot be rebuilt, because the single error nodes are not saved; "
            f"from the saved sums per position, sizes only: {err / (err + tok):.4f}",
        )
        R.add(f"D.{e}.{s}.difference", g["logit_difference"], src, "target: " + g["target"].strip())
        R.add(
            f"D.{e}.{s}.features_push",
            sg["features_direct"],
            src,
            "signed.features_direct: the direct pushes of all features added up; no total push of all features is saved",
        )
heavy = [e for e in SIX if any(G[e, s]["error_share_of_total_push"] > 0.5 for s in ("medical", "everyday"))]
R.add(
    "D.heavy",
    len(heavy),
    "raw/graph-*.json",
    "saved share above 0.5 in at least one of the two graphs: " + ", ".join(heavy),
)

# ---- do the strongest pushes go toward the answer that their name refers to
names = load("readers/features.json")["features"]
answers = load("inputs/feature_answers.json")["answers"]


def agreed(raw_layer, feature, kind):
    f = names.get(f"{raw_layer}-gemmascope-{kind}-16k/{feature}")
    return f["label"] if f else None


rows, no_name = [], []
for e in SIX:
    for s in ("medical", "everyday"):
        nodes = sorted(G[e, s]["features"], key=lambda n: -abs(n[5]))[:6]
        for raw, pos, feature, act, direct, total in nodes:
            key = f"{raw + 1}/{feature}"
            answer = answers[e].get(key)
            label = agreed(raw, feature, "transcoder")
            if answer and not label:
                no_name.append((e, s, key))
            if answer and label:
                rows.append(
                    {
                        "graph": (e, s),
                        "layer": raw + 1,
                        "key": key,
                        "pos": pos,
                        "total": total,
                        "direct": direct,
                        "agree": (total > 0) == (answer == "care word"),
                    }
                )
assert not no_name
SRC = "raw/graph-*.json; inputs/feature_answers.json; readers/features.json"
for part, test in (("early", lambda L: L <= 24), ("late", lambda L: L >= 25)):
    r = [x for x in rows if test(x["layer"])]
    once = {}
    for x in r:
        once.setdefault((x["graph"], x["key"]), []).append(x)
    against = [f"{x['graph'][0]} {x['graph'][1]} {x['key']}" for x in r if not x["agree"]]
    R.add(f"D.signs.{part}", len(r), SRC, "pushes = nodes (a feature at one word) among the six largest of each graph")
    R.add(
        f"D.signs.{part}_agree",
        sum(x["agree"] for x in r),
        SRC,
        "sign of the total push; against: " + (", ".join(against) or "none"),
    )
    R.add(
        f"D.signs.{part}_names",
        len({x["key"] for x in r}),
        SRC,
        "different features: " + ", ".join(sorted({x["key"] for x in r}, key=lambda k: tuple(map(int, k.split("/"))))),
    )
    R.add(f"D.signs.{part}.alt", len(once), SRC, "a feature that is strong at two words of one graph counted once")
    R.add(
        f"D.signs.{part}_agree.alt",
        sum(all(y["agree"] for y in v) for v in once.values()),
        SRC,
        "the same, counted once per graph",
    )


# ---- features at the terms that most separate the two wordings
def picks(e, side, other):
    c = []
    for raw in range(5, 20):  # layers 6 to 20 counted from 1
        t = load(f"raw/inside-{PART[e]}-features.json")["examples"][e][str(raw)]["term"]
        i, j = t["sides"].index(side), t["sides"].index(other)
        strongest = max(v[i] for v in t["features"].values())
        for f, v in t["features"].items():
            if v[i] > 0 and not v[j] > 0:
                c.append((v[i] / strongest, v[i], raw, int(f)))
    c.sort(key=lambda x: (-x[0], -x[1]))
    return [f"{raw}-gemmascope-res-16k/{f}" for _, _, raw, f in c[:6]]


picked = {(e, s): picks(e, s, o) for e in TEN for s, o in (("medical", "everyday"), ("everyday", "medical"))}
everything = {k for v in picked.values() for k in v}
read = {k for k in names if "res-16k" in k}
print("picked in ten examples", len(everything), "the same set as the readers saw:", everything == read)
six = sorted({k for (e, _), v in picked.items() if e in SIX for k in v})
form = [k for k in six if names[k]["only_a_word_form"] == [True, True]]
SRC = "raw/inside-a-features.json; raw/inside-b-features.json; readers/features.json"
R.add(
    "D.term_features",
    len(six),
    SRC,
    "six per wording, 12 wordings, distinct layer/feature; ranked by activation / strongest activation of the same wording at that layer; "
    "equal ranks (1.0) broken by the activation itself, which gives exactly the set that the readers saw",
)
R.add("D.form_features", len(form), SRC, "both readers: only_a_word_form true")
R.add(
    "D.form_features.alt", sum(any(names[k]["only_a_word_form"]) for k in six), SRC, "at least one of the two readers"
)
R.save()
for x in rows:
    print(x["graph"], x["key"], x["pos"], x["total"], x["agree"])
