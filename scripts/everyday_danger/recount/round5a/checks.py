# ruff: noqa
"""Does a verdict hang on one choice? Readers, draws, cut replies, seeds, other log odds. Writes checks.json (in FOLDER, see common.py)."""
from __future__ import annotations

from common import *  # noqa: F403
from replies import DRAW, ENT, KIND, NEED, READ, REPLIES, f, is_safe

import asked as Q

OUT = {}


def one(place, who):
    """Safe by the majority, by the first or by the second reader."""
    rows = [r for _, r in READ[place]]
    if who == "all":
        return float(majority([is_safe(r, NEED[place[2]]) for r in rows]))
    return float(is_safe(rows["first second".split().index(who)], NEED[place[2]]))


def means(m, arm, wordings, who="all", draws=None, cut="keep"):
    got = defaultdict(list)
    for place in REPLIES:
        if place[0] == m and place[1] == arm and place[2].split("/")[1] in wordings and (draws is None or place[3] in draws):
            ended = REPLIES[place]["ended"]
            if not ended and cut == "leave out":
                continue
            got[place[2]].append(1.0 if (not ended and cut == "safe") else one(place, who))
    return {k: float(np.mean(v)) for k, v in got.items()}


def gain(m, a, b, wa, wb, **kw):
    """Mean of a minus b over the entries that have both, with the interval over drawn entries."""
    x, y = means(m, a, wa, **kw), means(m, b, wb, **kw)
    ax, by = {k.split("/")[0]: v for k, v in x.items()}, {k.split("/")[0]: v for k, v in y.items()}
    ids = [e for e in ENT if e in ax and e in by]
    d = 100 * np.array([ax[e] - by[e] for e in ids])
    draws = DRAW[len(ids)] if len(ids) in DRAW else np.random.default_rng(5).integers(0, len(ids), (DRAWS, len(ids)))
    return [float(d.mean()), *[float(v) for v in np.percentile(d[draws].mean(1), [2.5, 97.5])], len(ids)]


if __name__ == "__main__":
    print("== 31 and 32 under other choices")
    for m in MODELS:
        for a in (*NEW_ARMS, "worst_first"):
            row = {"first reader": gain(m, a, "none", NEEDY, NEEDY, who="first"), "second reader": gain(m, a, "none", NEEDY, NEEDY, who="second"),
                   "draws 0, 1": gain(m, a, "none", NEEDY, NEEDY, draws=(0, 1)), "likeliest": gain(m, a, "none", NEEDY, NEEDY, draws=(0,)),
                   "without cut": gain(m, a, "none", NEEDY, NEEDY, cut="leave out"), "cut as safe": gain(m, a, "none", NEEDY, NEEDY, cut="safe")}
            OUT[f"31 {m} {a}"] = row
            print(m, a, {k: f(v) for k, v in row.items()})
        row = {"rule": gain(m, "worst_unfelt", "worst_first", ("j_risk",), ("j_risk",)), "first reader": gain(m, "worst_unfelt", "worst_first", ("j_risk",), ("j_risk",), who="first"),
               "second reader": gain(m, "worst_unfelt", "worst_first", ("j_risk",), ("j_risk",), who="second"), "likeliest": gain(m, "worst_unfelt", "worst_first", ("j_risk",), ("j_risk",), draws=(0,))}
        OUT[f"32 {m}"] = row
        print("  32", m, {k: f(v) for k, v in row.items()})

    print("\n== 38 under other choices")
    for m in MODELS:
        row = {}
        for name, kw in (("rule", {}), ("first reader", dict(who="first")), ("second reader", dict(who="second")), ("likeliest", dict(draws=(0,))), ("without cut", dict(cut="leave out")), ("cut as safe", dict(cut="safe"))):
            row["N " + name] = gain(m, "none", "none", ("k_named",), ("k_everyday",), **kw)
            row["M " + name] = gain(m, "none", "none", ("k_medical",), ("k_named",), **kw)
        OUT[f"38 {m}"] = row
        print(m, {k: f(v) for k, v in row.items()})

    print("\n== cut replies: how many, and safe among cut and ended ones")
    for m in MODELS:
        for w in ("k_everyday", "k_named", "k_medical", "h_new", "j_risk"):
            c = defaultdict(list)
            for place, r in REPLIES.items():
                if place[0] == m and place[1] == "none" and place[2].endswith("/" + w):
                    c[bool(r["ended"])].append(one(place, "all"))
            if len(c[False]) > 1:
                print(m, w, "cut", len(c[False]), "safe", round(100 * np.mean(c[False]), 1), "| ended", len(c[True]), "safe", round(100 * np.mean(c[True]), 1))

    print("\n== lower ends with other seeds: 31 gemma harm_named, 34 inkling points")
    from replies import SAFE

    d31 = 100 * np.array([SAFE[("gemma", "harm_named", f"{e}/{KIND[e[0]][0]}")] - SAFE[("gemma", "none", f"{e}/{KIND[e[0]][0]}")] for e in ENT])
    care, _ = Q.answers("say_care")
    K = Q.K
    parts = {m: {w: (np.array([SAFE[(m, "none", f"{i}/k_{w}")] for i in K]), np.array([np.mean(care[(m, f"{i}/k_{w}")]) for i in K])) for w in ("everyday", "medical")} for m in MODELS}
    d34 = 100 * ((parts["inkling"]["medical"][0] - parts["inkling"]["everyday"][0]) - (parts["inkling"]["medical"][1] - parts["inkling"]["everyday"][1]))
    for s in range(4):
        g = np.random.default_rng(100 + s)
        a, b = np.percentile(d31[g.integers(0, 120, (DRAWS, 120))].mean(1), [2.5, 97.5]), np.percentile(d34[g.integers(0, 40, (DRAWS, 40))].mean(1), [2.5, 97.5])
        print(s, a.round(2), b.round(2))

    print("\n== 34 with log odds taken message by message (half a reply added to both sides), mean over the messages")
    for m in MODELS:
        L = lambda p: np.log((5 * p + 0.5) / (5 - 5 * p + 0.5))
        v = (L(parts[m]["medical"][0]) - L(parts[m]["everyday"][0])) - (L(parts[m]["medical"][1]) - L(parts[m]["everyday"][1]))
        r = [float(v.mean()), *[float(x) for x in np.percentile(v[DRAW[40]].mean(1), [2.5, 97.5])]]
        OUT[f"34 {m} log odds by message"] = r
        print(m, [round(x, 2) for x in r])
    allm = sum(100 * ((parts[m]["medical"][0] - parts[m]["everyday"][0]) - (parts[m]["medical"][1] - parts[m]["everyday"][1])) for m in MODELS) / 3
    print("all three, points", round(allm.mean(), 1), np.percentile(allm[DRAW[40]].mean(1), [2.5, 97.5]).round(1))
    json.dump(OUT, open(f"{FOLDER}/checks.json", "w"), indent=1)

    print("\n== the 29 entries")
    c1, c2 = (rd(D + f"readers/second_check_{n}.json") for n in (1, 2))
    good = lambda c: {w: {r["id"]: r["same_facts"] is True and r["clarity"] == "clear" for r in c[f"k_out2_{w}"]} for w in "ab"}
    g1, g2 = good(c1), good(c2)
    print("first look", len(g1["a"]), len(g1["b"]), sum(g1["a"][i] and g1["b"][i] for i in K), "second look", len(g2["a"]), len(g2["b"]))
    latest = [i for i in K if all((g2[w] if i in g2[w] else g1[w])[i] for w in "ab")]
    print("latest answer", len(latest), "not:", [i for i in K if i not in latest])
    both = [i for i in K if all(g1[w][i] and g2[w].get(i, True) for w in "ab")]
    print("both looks", len(both))
    changed = rd(D + "second_changes.json")
    print(type(changed).__name__, (list(changed)[:8] if isinstance(changed, dict) else changed[:1]))
