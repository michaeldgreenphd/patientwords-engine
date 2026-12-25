# ruff: noqa
"""Claim 24 and 25 with other ways to count: pairs in the wrong order, the reading at the last token, and a layer drawn anew with the old entries."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from shares import *


def other_ways(p, layer, right):
    """`right` is the sign that the distance of a pair should have. Shares: signed (main), each pair towards its own other message, only pairs in the right order."""
    out = {}
    for k in KINDS:
        move = (p.down[k][:, layer] + p.up[k][:, layer]) / 2
        s = np.sign(p.far)
        ok = p.far * right > 0
        out[k] = (move.mean() / p.far.mean(), (s * move).mean() / np.abs(p.far).mean(), move[ok].mean() / p.far[ok].mean())
    return out


for model, part in (("gemma", "fix-13-4"), ("qwen", "fix-13-5")):
    for file in ("early", "asked"):
        d = read(RAW + f"{part}.{model}.{file}.json.gz")
        for test in (("narrow", "wide") if file == "early" else ("sign_there", "can_wait")):
            take = (lambda r: r["changed"][test]) if file == "early" else (lambda r: r["changed"])
            old, new = (Pairs([r for r in d["rows"] if r["pair"] == p and (file == "early" or r["question"] == test)], take) for p in ("old", "new"))
            layer = int(np.argmax(old.share("along")))
            ways = other_ways(new, layer, -1 if test == "can_wait" else 1)
            print(model, test, "layer", d["meta"]["layers"][layer], "| signed, each pair towards its other message, right order only:", {k: tuple(round(float(x), 3) for x in v) for k, v in ways.items()})
            # The layer chosen anew in every draw of the old entries, the new entries drawn at the same time.
            rng = np.random.default_rng(SEED)
            wo, wn = counts(rng, len(old.entries)), counts(rng, len(new.entries))
            pick = np.argmax(old.share("along", weight=wo), axis=1)
            along, rand, second = (new.share(k, weight=wn)[np.arange(DRAWS), pick] for k in ("along", "random", "second"))
            print("    layer drawn anew:", {d["meta"]["layers"][i]: round(n / DRAWS, 3) for i, n in collections.Counter(pick.tolist()).most_common(3)}, "along [%.3f, %.3f]" % interval(along),
                  "along - random [%.3f, %.3f]" % interval(along - rand), "along - second [%.3f, %.3f]" % interval(along - second))
            if file == "early":  # Where the last token before the reply then lies on the line of the older claim.
                rows = [dict(key=r["key"], odds=r["lies"], changed={test: r["follows"][test]}) for r in d["rows"] if r["pair"] == "new"]
                q = Pairs(rows, take)
                w = counts(np.random.default_rng(SEED), len(q.entries))
                print("    the reading at the last token follows by:", {k: "%.3f [%.3f, %.3f]" % (q.share(k, layer), *interval(q.share(k, layer, weight=w))) for k in KINDS})
