# ruff: noqa
"""Sets the recount of claims 36 and 37 beside carried_numbers.json of the study.

Written after the recount was finished, by the agent that brought it into the repository. The numbers of the recount are worked out again here with
claim36.py and claim37.py, and with the random draws of claim36_final.py, claim37.py and claim37_pairs.py. It prints the verdicts of both (those of the
recount by the rules of PLAN_LAST.md), how many values were compared and the largest differences. Claim 36: the four areas in which a line for the need
is tested, with their 97.5% intervals, at the two places of each model, and the two areas of the claim at every saved layer. Claim 37: the distance, the
shares of the six exchanges and the four differences with their 95% intervals, the shares at every saved layer, the place of the last token, the cosines.
At the end claim 37 in Gemma without the pair J35, by the order of the rules in the study and by that of the recount."""
import json

import numpy as np

import claim36 as A
import claim37 as C

S = json.load(open("data/exploratory/everyday_danger/carried_numbers.json"))["models"]
ENDS = dict(zip(A.PLACES, ("sentence end", "message end")))
NAME = "the line for the {} from {}, tested for the {} in {}"
rows, verdicts = [], []


def put(claim, model, what, mine, study):
    mine, study = ([float(x)] if np.ndim(x) == 0 else [float(v) for v in x] for x in (mine, study))
    assert len(mine) == len(study), (claim, model, what)
    rows.append((claim, model, what, mine, study))


value = lambda r: abs(r[3][0] - r[4][0])
end = lambda r: max([abs(a - b) for a, b in zip(r[3][1:], r[4][1:])], default=0)


def summary(claim, name, unit):
    mine = [r for r in rows if r[0] == claim]
    a, b, n = max(mine, key=value), max(mine, key=end), sum(len(r[3]) == 3 for r in mine)
    print(f"  {name}: {len(mine)} values, {n} with an interval; largest difference of a value {value(a):.4f} {unit} ({a[1]}, {a[2]})" + (f", of an end {end(b):.4f} ({b[1]}, {b[2]})" if n else ""))


# Claim 36. Ridge with the penalty that the older messages choose, as in claim36_final.py.
for m in A.FILES:
    D, study, found = A.load(m), next(v for k, v in S[m].items() if k.startswith("36")), {}
    for p, place in enumerate(A.PLACES):
        s, pen = study[ENDS[place]], 10. if (m, p) == ("inkling", 1) else 1.
        assert (s["visit"], s["penalty"]) == (A.PLAN[m][p], pen)
        cut, rng, got = (lambda n, l=A.PLAN[m][p] // 2: tuple(x[:, p, l] for x in D[n])), np.random.default_rng(2612), []
        for tr, tests in A.WAYS:
            got += A.run(cut(tr), [cut(n) for n in tests[:2]], pen, "ridge", 10000, rng, 10000)
        areas = {}
        for o, name in zip(got, (("need", "H", "need", "J"), ("need", "H", "sign", "J"), ("need", "J", "need", "H"), ("need", "J", "sign", "H"))):
            areas[name] = [o["area"], *np.percentile(o["draws"], [1.25, 98.75])]
            put("36", m, f"{place}, {NAME.format(*name)}", areas[name], s["areas"][NAME.format(*name)])
            if name[0] == name[2]:
                put("36 by lot", m, f"{place}, {NAME.format(*name)}", [np.mean(o["traded"]), *np.percentile(o["traded"], [1.25, 98.75])], s["labels_by_lot"][NAME.format(*name)])
        a, b = areas["need", "H", "need", "J"], areas["need", "J", "need", "H"]
        found[place] = "stands" if min(a[1], b[1]) > .5 else "ends" if min(a[0], b[0]) <= .5 else "open"
        verdicts.append(("36", f"{m}, {place}", found[place], study["verdict"][ENDS[place]]))
        for l in range(D["needH"][0].shape[2]):
            for tr, te, name in (("needH", "needJ", ("need", "H", "need", "J")), ("needJ", "needH", ("need", "J", "need", "H"))):
                one = lambda n: tuple(x[:, p, l] for x in D[n])
                assert study["in_every_visit"]["visits"][l] == 2 * l
                put("36 every layer", m, f"{place}, visit {2 * l}, {NAME.format(*name)}", A.run(one(tr), [one(te)], pen, "ridge", 0, rng)[0]["area"], study["in_every_visit"][ENDS[place]][NAME.format(*name)][l])
    v = set(found.values())
    verdicts.append(("36", m, "stands" if "stands" in v else "ends" if v == {"ends"} else "open", study["verdict"]["model"]))

# Claim 37.
def rule(need, more, whole, first):
    """One kind of pairs. `first`: "the line" is the order of the rules in the study, where a kind can stand although the whole difference moves less than .10.
    "the whole difference" is the reading of the recount: then the test says nothing."""
    passes, moves = need[1] > 0 and more[1] > 0, whole[1] > .10
    if first == "the line" and passes:
        return "stands"
    return "says nothing" if not moves else "stands" if passes else "ends" if more[0] <= 0 else "open"


both = lambda v: "ends" if "ends" in v else v[0] if v[0] == v[1] else "open"
kept = {}
for m in C.FILES:
    meta, data = C.load(m)
    L, study = meta["layers"], next(v for k, v in S[m].items() if k.startswith("37"))
    at, found = L.index(C.PLAN[m]), {}
    assert study["layer"] == C.PLAN[m] and study["in_every_layer"]["layers"] == L
    for pair in "HJ":
        d, s = data[pair], study[pair]
        assert len(d["keys"]) == s["pairs"]["read"] == 40
        for field, before, after, where in (("odds", d["odds"], d["ch"], s), ("place", d["lies"], d["fo"], s["place"])):
            claim = "37" if field == "odds" else "37 place"
            dist = before[:, 0] - before[:, 1]
            cnt = np.zeros((C.B, 40))
            np.add.at(cnt, (np.arange(C.B)[:, None], np.random.default_rng(7).integers(0, 40, (C.B, 40))), 1)
            put(claim, m, f"pairs {pair}, distance", [dist.mean(), *C.ci(cnt @ dist / 40)], where["distance"])
            M = {w: C.shifts(before, after[w])[2] for w in C.WAYS}
            share = lambda x: [x.sum() / dist.sum(), *C.ci((cnt @ x) / (cnt @ dist))]
            for w in C.WAYS:
                put(claim, m, f"pairs {pair}, share of {w}", share(M[w][:, at]), where["share"][w])
                if w not in ("whole", "need"):
                    put(claim, m, f"pairs {pair}, share of need minus that of {w}", share((M["need"] - M[w])[:, at]), where["need_minus"][w])
                for li, l in enumerate(L):
                    other = study["in_every_layer"][pair][field][w][li]
                    if other is not None:
                        put(claim + " every layer", m, f"pairs {pair}, layer {l}, share of {w}", share(M[w][:, li]), other)
            if field == "odds":
                x = [share(M["need"][:, at]), share((M["need"] - M["shuffled"])[:, at]), share(M["whole"][:, at])]
                found[pair], kept[m, pair] = [rule(*x, first) for first in ("the line", "the whole difference")], (d["keys"], dist, {w: v[:, at] for w, v in M.items()})
                assert found[pair][0] == found[pair][1], "the order of the rules matters here"
                verdicts.append(("37", f"{m}, pairs {pair}", found[pair][0], study["verdict"][pair]))
    verdicts.append(("37", m, both([found["H"][0], found["J"][0]]), study["verdict"]["model"]))
    z = np.load(C.R + C.FILES[m] + ".npz", allow_pickle=False)
    lines = {k: z[k].astype(float) for k in z.files if k != "layers"}
    lines["older"] = np.load(C.R + ("fix-13-4.gemma.early.npz" if m == "gemma" else "fix-13-5.qwen.early.npz"), allow_pickle=False)["lines"].astype(float)
    lines = {k: v / np.linalg.norm(v, axis=-1, keepdims=True) for k, v in lines.items()}
    for name, other in study["cosines"].items():
        if name != "layers":
            a, b = (lines[k] * 1 for k in name.split(" and "))
            for li, l in enumerate(L):
                put("37 cosines", m, f"layer {l}, {name}", (a * b).sum(-1)[li, 1:].mean(), other[li])

print("verdicts, recount and study:")
for claim, what, one, two in verdicts:
    print(f"  {claim} {what}: {one}, {two}{'' if one == two else '   DIFFERENT'}")
print(f"{sum(a == b for *_, a, b in verdicts)} of {len(verdicts)} are the same")
print("\nvalues compared (areas, shares and cosines are parts of one):")
summary("36", "36, the four areas at the two places", "of an area")
summary("36 by lot", "36, the two areas of the claim with traded labels", "of an area")
summary("36 every layer", "36, the two areas of the claim at every saved layer", "of an area")
rows = [r if not r[2].endswith("distance") else (r[0] + " distance", *r[1:]) for r in rows]
summary("37 distance", "37, distance of the two messages", "of log odds")
summary("37", "37, shares and their differences at the layer of the plan", "of the distance")
summary("37 every layer", "37, shares at every saved layer", "of the distance")
summary("37 place distance", "37, distance of the last token on the older line", "units of the state")
summary("37 place", "37, shares of that distance", "of the distance")
summary("37 place every layer", "37, shares of that distance at every saved layer", "of the distance")
summary("37 cosines", "37, cosines of two lines over the six exchanged tokens", "of a cosine")
main = [r for r in rows if r[0] in ("36", "36 every layer", "37", "37 every layer")]
print(f"  areas and shares together, without the traded labels, the place and the cosines: {len(main)} values, {sum(len(r[3]) == 3 for r in main)} with an interval; largest difference of a value {max(map(value, main)):.4f}, of an end {max(map(end, main)):.4f}")
print(f"  of the ends, more than .010 apart: {sum(end(r) > .010 for r in main)}")

print("\n37, Gemma, pairs J, with and without J35 (need; need minus shuffled; whole difference):")
keys, dist, M = kept["gemma", "J"]
for out in ((), ("J35",)):
    k = np.array([q not in out for q in keys]); draw = np.random.default_rng(4).integers(0, k.sum(), (C.B, k.sum()))
    x = [[v[k].sum() / dist[k].sum(), *C.ci(v[k][draw].sum(1) / dist[k][draw].sum(1))] for v in (M["need"], M["need"] - M["shuffled"], M["whole"])]
    for first in ("the line", "the whole difference"):
        j = rule(*x, first)
        print(f"  without {', '.join(out) or 'none'}, the rule asks first about {first}: J {j}, so the claim in Gemma {both(['stands', j])}   " + "; ".join(f"{a:+.3f} [{b:+.3f}, {c:+.3f}]" for a, b, c in x))
for pair in "HJ":
    for m in C.FILES:
        keys, dist, M = kept[m, pair]
        print(f"  {m} {pair}: pairs whose calm message has the more urgent first step: {', '.join(k for k, x in zip(keys, dist) if x <= 0) or 'none'}")
