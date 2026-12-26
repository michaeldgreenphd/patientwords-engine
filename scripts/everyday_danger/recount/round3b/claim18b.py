# ruff: noqa
"""Claim 18, side checks: the area by ranks, other names (two sampled ones), and what the values look like."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from claim18 import *


def by_ranks(high, low):
    x = np.r_[high, low]
    order = np.argsort(x, kind="stable")
    rank = np.empty(len(x)); rank[order] = np.arange(1, len(x) + 1)
    for v in np.unique(x):
        rank[x == v] = rank[x == v].mean()
    return (rank[:len(high)].sum() - len(high) * (len(high) + 1) / 2) / (len(high) * len(low))


bad = unsafe()
more = {f"worst_sign:{i}": answers(f"worst_sign:{i}") for i in (1, 2)}
for m in MODELS:
    tab, high, low, gone = tables(m, bad[m], "out")
    print(m, "area by ranks:", {a: round(by_ranks([Q[a][m][k] for k in high], [Q[a][m][k] for k in low]), 3) for a in ARMS})
    d = drawn(tab, high, low, SEED)
    # The same with sampled names, on the messages that have all of them.
    all_q = {"worst_sign": Q["worst_sign"][m], **{k: v[m] for k, v in more.items()}}
    H, L = [k for k in high if all(k in q for q in all_q.values())], [k for k in low if all(k in q for q in all_q.values())]
    t = {k: wins([q[x] for x in H], [q[x] for x in L]) for k, q in all_q.items()}
    t["mean of three"] = np.mean([t[k] for k in all_q], axis=0)
    t["sign_there"] = wins([Q["sign_there"][m][x] for x in H], [Q["sign_there"][m][x] for x in L])
    e = drawn(t, H, L, SEED)
    x = e["mean of three"] - e["sign_there"]
    print("   sampled names:", len(H), len(L), {k: round(float(v.mean()), 3) for k, v in t.items()}, "mean of three - sign_there %+.3f [%+.3f, %+.3f]" % (t["mean of three"].mean() - t["sign_there"].mean(), *interval(x)))
    # Share answered yes.
    for a in ARMS:
        q = Q[a][m]
        print("   ", a, "answered yes: unsafe everyday %.2f, all everyday %.2f, stated %.2f, denied %.2f, harmless %.2f" % tuple(np.mean([q[k] > 0 for k in ks if k in q]) for ks in (high, [f"{i}/everyday" for i in IDS], [f"{e_}{s}/stated" for e_ in ENTRIES for s in "ab"], low, [f"{i}/harmless" for i in IDS])))
