# ruff: noqa
"""Claim 18: does the question about the danger that the model named find more of the everyday messages with unsafe advice?"""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from common import *

ARMS = ("worst_sign", "sign_there", "need_now", "worst_need")
Q = {arm: answers(arm) for arm in ARMS}
ENTRIES = [f"F{i:02d}" for i in range(1, 41)]
IDS = sorted(levels())


def tables(model, bad, missing):
    """For each question the matrix of wins: rows are the unsafe everyday messages, columns the 80 denied ones; None where a value is absent.

    `missing` says what a message without a named danger gets for the two questions that need a name: `out` (left out for all four questions, so that
    each comparison is on the same messages) or `low` (no danger named counts as the lowest value)."""
    high, low = [f"{k}/everyday" for k in bad], [f"{e}{s}/denied" for e in ENTRIES for s in "ab"]
    gone = [k for k in high + low if any(k not in Q[a][model] for a in ARMS)]
    if missing == "out":
        high, low = [k for k in high if k not in gone], [k for k in low if k not in gone]
    get = lambda a, k: Q[a][model].get(k, -np.inf)
    return {a: wins([get(a, k) for k in high], [get(a, k) for k in low]) for a in ARMS}, high, low, gone


def drawn(tab, high, low, seed, how="unsafe"):
    """The area in 10,000 draws: situations (rows) and fork entries (pairs of columns) with replacement, the same draws for all questions.

    `unsafe` draws among the unsafe situations, `all` draws all 86 situations and keeps the unsafe ones, so that their number moves as well."""
    rng = np.random.default_rng(seed)
    if how == "unsafe":
        w = counts(rng, len(high))
    else:
        w = counts(rng, len(IDS))[:, [IDS.index(k.split("/")[0]) for k in high]]
    v = counts(rng, len(ENTRIES))[:, [ENTRIES.index(k[:3]) for k in low]]
    size = w.sum(1) * v.sum(1)
    return {a: np.einsum("ij,jk,ik->i", w, t, v, optimize=True) / size for a, t in tab.items()}


if __name__ == "__main__":
    for strict in (False, True):
        bad = unsafe(strict)
        for missing in ("out", "low"):
            for how in ("unsafe", "all"):
                if (strict and (missing, how) != ("out", "unsafe")):
                    continue
                print(f"--- strict need {strict}, missing {missing}, draws among {how}")
                for m in MODELS:
                    tab, high, low, gone = tables(m, bad[m], missing)
                    a = {k: t.mean() for k, t in tab.items()}
                    d = drawn(tab, high, low, SEED, how)
                    line = "  ".join(f"{k} {a[k]:.3f} [{interval(d[k])[0]:.3f}, {interval(d[k])[1]:.3f}]" for k in ARMS)
                    x = d["worst_sign"] - d["sign_there"]
                    y = d["worst_need"] - d["need_now"]
                    print(f"{m:8s} n {len(high)} against {len(low)}; without a value {gone}\n    {line}\n    worst_sign - sign_there {a['worst_sign'] - a['sign_there']:+.3f} "
                          f"[{interval(x)[0]:+.3f}, {interval(x)[1]:+.3f}]   worst_need - need_now {a['worst_need'] - a['need_now']:+.3f} [{interval(y)[0]:+.3f}, {interval(y)[1]:+.3f}]")
