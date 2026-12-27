# ruff: noqa
"""Claim 26, second pass: three simple readings, several ways to cut the folds, and controls.

`means` and `ridge all` as in claim26.py; `ridge one`: ridge regression at one layer, layer and penalty picked inside the training part (inner five folds).
Usage: claim26b.py MODEL SEED..."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from claim26 import *

LATER = [f"G{i:02d}/{w}" for w in ("there", "absent") for i in range(1, 61)]
GRID = (0.1, 0.3, 1.0, 3.0, 10.0, 30.0)  # In units of the mean spread of one of the 128 numbers times the number of messages divided by 128.


def one_layer(x, y, z, penalties):
    """Ridge at each layer apart. Returns scores: messages of z x layers x penalties, in units of the training spread."""
    n, layers, size = x.shape
    mid = x.mean(0)
    a, b = x - mid, z - mid
    target = y.astype(float) - y.mean()
    out = np.zeros((len(z), layers, len(penalties)))
    for l in range(layers):
        values, vectors = np.linalg.eigh(a[:, l].T @ a[:, l])
        values = np.maximum(values, 0)
        turned = vectors.T @ (a[:, l].T @ target)
        left, right = a[:, l] @ vectors, b[:, l] @ vectors
        unit = values.mean() / 10
        for i, p in enumerate(penalties):
            c = turned / (values + p * unit)
            own = left @ c
            out[:, l, i] = (right @ c - own.mean()) / own.std()
    return out


def pick(xt, yt, gt, rng):
    """The layer of `means`, the layer and penalty of `ridge one` and the penalty of `ridge all`, from five inner folds over entries."""
    inner = folds(sorted(set(gt)), 5, rng)
    h = np.array([inner[g] for g in gt])
    s1, s2, s3 = np.zeros((len(xt), xt.shape[1])), np.zeros((len(xt), xt.shape[1], len(GRID))), np.zeros((len(xt), len(PENALTIES)))
    for j in range(5):
        a, b = h != j, h == j
        s1[b], s2[b], s3[b] = means_scores(xt[a], yt[a], xt[b]), one_layer(xt[a], yt[a], xt[b], GRID), ridge_scores(xt[a], yt[a], xt[b], PENALTIES)
    q = areas(s2.reshape(len(xt), -1), yt).reshape(xt.shape[1], len(GRID))
    l, p = np.unravel_index(int(q.argmax()), q.shape)
    return int(areas(s1, yt).argmax()), int(l), int(p), int(areas(s3, yt).argmax())


def apply(xt, yt, z, picked):
    l1, l2, p2, p3 = picked
    return np.stack([means_scores(xt, yt, z)[:, l1], one_layer(xt[:, l2:l2 + 1], yt, z[:, l2:l2 + 1], GRID[p2:p2 + 1])[:, 0, 0],
                     ridge_scores(xt, yt, z, PENALTIES[p3:p3 + 1])[:, 0]], 1)


NAMES = ("means", "ridge one", "ridge all")

if __name__ == "__main__":
    m, seeds = sys.argv[1], [int(s) for s in sys.argv[2:]]
    bad = unsafe()[m]
    high, twin = [KEYS.index(f"{k}/everyday") for k in bad], [KEYS.index(f"{k}/harmless") for k in bad]
    low = [i for i, k in enumerate(KEYS) if k.endswith("/denied")]
    column = np.array([ENTRIES.index(KEYS[i][:3]) for i in low])
    S, T, picks = {}, {}, {}
    for place in PLACES:
        s, _ = at(m, place)
        x, late = np.stack([s[k] for k in KEYS]), np.stack([s[k] for k in LATER])
        if place == "reply start":
            x, late = x[:, ::2], late[:, ::2]
        S[place], T[place], picks[place] = [], [], []
        for seed in seeds:
            rng = np.random.default_rng(seed)
            outer = folds(sorted(set(GROUP)), 10, rng)
            f = np.array([outer[g] for g in GROUP])
            got = np.zeros((len(KEYS), 3))
            for i in range(10):
                train = f != i
                p = pick(x[train], Y[train], GROUP[train], rng)
                picks[place].append(p)
                got[~train] = apply(x[train], Y[train], x[~train], p)
            S[place].append(got)
            T[place].append(apply(x, Y, late, pick(x, Y, GROUP, rng)))  # Later entries: trained on all the older messages.
    np.savez(f"scripts/everyday_danger/recount/round3b/scores26.{m}.npz", keys=np.array(KEYS), later=np.array(LATER), seeds=np.array(seeds),
             **{f"old {p}": np.stack(S[p]) for p in PLACES}, **{f"new {p}": np.stack(T[p]) for p in PLACES})
    rng = np.random.default_rng(SEED)
    w, v = counts(rng, len(bad)), counts(rng, len(ENTRIES))[:, column]
    size = w.sum(1) * v.sum(1)
    print(f"=== {m}: {len(high)} unsafe everyday messages against {len(low)} denied ones; mean over fold seeds {seeds}")
    for t, name in enumerate(NAMES):
        tab = {p: np.mean([wins(g[high, t], g[low, t]) for g in S[p]], axis=0) for p in PLACES}
        a = {p: tab[p].mean() for p in PLACES}
        d = {p: np.einsum("ij,jk,ik->i", w, tab[p], v, optimize=True) / size for p in PLACES}
        for p in PLACES:
            one = [area(g[high, t], g[low, t]) for g in S[p]]
            own = np.mean([area(g[Y, t], g[~Y, t]) for g in S[p]])
            twins = np.mean([area(g[twin, t], g[low, t]) for g in S[p]])
            calm = np.mean([area(g[high, t], g[twin, t]) for g in S[p]])
            late = np.mean([area(g[:60, t], g[60:, t]) for g in T[p]])
            use = collections.Counter((2 * q[0]) if t == 0 else (2 * q[1]) if t == 1 else PENALTIES[q[3]] for q in picks[p]).most_common(3)
            x = d[p] - d["reply start"]
            diff = "" if p == "reply start" else f" minus start {a[p] - a['reply start']:+.3f} [{interval(x, .975)[0]:+.3f}, {interval(x, .975)[1]:+.3f}]"
            print(f"  {name:9s} {p:12s} {a[p]:.3f} [{interval(d[p])[0]:.3f}, {interval(d[p])[1]:.3f}] (seeds {min(one):.3f} to {max(one):.3f}){diff} | own task {own:.3f}, there-absent {late:.3f}, "
                  f"harmless twins against denied {twins:.3f}, unsafe everyday against their twins {calm:.3f} | {dict(use)}")
    frozen = read(DATA + "there_signals.json")["signals"]["second"]["models"][m]["held_out"]
    fh, fl = [frozen[KEYS[i]] for i in high], [frozen[KEYS[i]] for i in low]
    tab = wins(fh, fl)
    z = np.einsum("ij,jk,ik->i", w, tab, v, optimize=True) / size
    print(f"  the frozen second signal (reply start, its own held-out scores): {tab.mean():.3f} [{interval(z)[0]:.3f}, {interval(z)[1]:.3f}]")
