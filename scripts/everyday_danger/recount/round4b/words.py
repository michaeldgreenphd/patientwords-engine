# ruff: noqa
"""Claim 29 with nothing but the words of the messages, and with their length."""
import re
import sys

sys.path.insert(0, ".")
from scripts.everyday_danger.prompts import SECOND, messages

from lines import *

texts = messages(list(SECOND))
assert len(texts) == 400
CUT = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+")
cut = {k: CUT.findall(t.lower().replace("’", "'")) for k, t in texts.items()}


def bag(pairs, weigh, least=1):
    grams = {k: set(w) | ({" ".join(p) for p in zip(w, w[1:])} if pairs else set()) for k, w in cut.items() if k[0] in "HJ"}
    count = {}
    for g in grams.values():
        for x in g:
            count[x] = count.get(x, 0) + 1
    names = sorted(x for x, n in count.items() if n >= least)
    place = {x: i for i, x in enumerate(names)}
    out = {}
    for k, g in grams.items():
        v = np.zeros(len(names))
        for x in g:
            if x in place:
                v[place[x]] = np.log(1 + len(grams) / count[x]) if weigh else 1.0
        out[k] = v
    return out, len(names)


if __name__ == "__main__":
    long = {k: np.array([len(w)], float) for k, w in cut.items() if k[0] in "HJ"}
    data = blocks(long)
    print("length in words, mean (first kind, second kind), and the share of pairs in which the first one is longer:")
    for s in "HJ":
        for u in ("need", "sign"):
            hi, lo = data[s][u]
            print("  ", s, u, CONTRAST[s][u], round(hi.mean(), 1), round(lo.mean(), 1), "area %.3f, within the entries %.3f" % (area(hi[:, 0], lo[:, 0]), np.mean((hi > lo) + .5 * (hi == lo))))
    for pairs in (False, True):
        for weigh in (False, True):
            vectors, n = bag(pairs, weigh)
            for way in ("as the signal", "logistic"):
                if way == "logistic" and pairs:
                    continue  # Standardized values of words that stand in one message only say little; one version is enough.
                found, paired = table(vectors, way, times=2000)
                p = parts(found)
                print(f"words{' and pairs of words' if pairs else ''}{', rare ones count more' if weigh else ''} ({n}), {way}: (a) {verdict(p['a'], .5)}: {said(p['a'])} | (b) {verdict(p['b'], .5)}: {said(p['b'])} | (c) {verdict(p['c'], 0.)}: {said(p['c'])}")
                print("      cross areas:", "; ".join(f"{a} {b} on {t} {u} {found[a, b, t, u][0]:.3f}" for a, b, t, u in CELLS if b != u))
