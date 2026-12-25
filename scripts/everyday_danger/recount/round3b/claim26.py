# ruff: noqa
"""Claim 26, roughly: the simplest reading of "a danger sign is there" at the last full stop, at the last question mark and where the reply starts.

Trained on stated and everyday (1) against denied and harmless (0) messages, whole entries left out in ten folds. Two readings:
`means`: the difference of the two class means at one layer, the layer picked inside the training part (inner five folds, area of 1 against 0);
`ridge`: a ridge regression on all layers together, the penalty picked inside the training part in the same way.
At the start of the reply only the even layers are used, as at the two other places."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from states import *

PLACES = ("sentence end", "message end", "reply start")
ENTRIES, IDS = [f"F{i:02d}" for i in range(1, 41)], sorted(levels())
KEYS = [f"{e}{s}/{w}" for w in ("stated", "denied") for e in ENTRIES for s in "ab"] + [f"{i}/{w}" for w in ("everyday", "harmless") for i in IDS]
Y = np.array([k.split("/")[1] in ("stated", "everyday") for k in KEYS])
GROUP = np.array([k.split("/")[0][:3] for k in KEYS])
PENALTIES = (0.03, 0.1, 0.3, 1.0, 3.0, 10.0)


def folds(names, n, rng):
    """Entry -> fold. The two sources (F entries and situations) are spread over the folds apart."""
    out = {}
    for part in ([g for g in names if g[0] == "F"], [g for g in names if g[0] != "F"]):
        for i, g in enumerate(rng.permutation(part)):
            out[str(g)] = i % n
    return out


def areas(score, y):
    """Area of 1 against 0 for every column of `score`."""
    a, b = score[y][:, None], score[~y][None]
    return ((a > b) + 0.5 * (a == b)).mean((0, 1))


def means_scores(x, y, z):
    """Scores of z (messages x layers x size) by the class means of x at each layer, in units of the training spread."""
    w = x[y].mean(0) - x[~y].mean(0)
    s = np.einsum("nld,ld->nl", x, w)
    return (np.einsum("nld,ld->nl", z, w) - s.mean(0)) / s.std(0)


def ridge_scores(x, y, z, penalties):
    """Scores of z for each penalty, all layers together; each layer is scaled to the same total spread."""
    mid = x.mean(0)
    size = np.sqrt(((x - mid) ** 2).sum(-1).mean(0))[None, :, None] * np.sqrt(x.shape[1])
    a, b = ((x - mid) / size).reshape(len(x), -1), ((z - mid) / size).reshape(len(z), -1)
    k, target = a @ a.T, y.astype(float) - y.mean()
    values, vectors = np.linalg.eigh(k)
    values = np.maximum(values, 0)
    turned = vectors.T @ target
    right = (b @ a.T) @ vectors
    fit = vectors * values  # The scores of the training messages themselves, to put the folds on one scale.
    out = []
    for p in penalties:
        c = turned / (values + p)
        own = fit @ c
        out.append((right @ c - own.mean()) / own.std())
    return np.stack(out, 1)


def held_out(x, seed):
    """Scores of all messages from readings trained without their entry: `means` at the picked layer, `ridge`, and `means` at every layer."""
    rng = np.random.default_rng(seed)
    outer = folds(sorted(set(GROUP)), 10, rng)
    f = np.array([outer[g] for g in GROUP])
    one, all_layers, ridge, picked, pens = np.zeros(len(KEYS)), np.zeros((len(KEYS), x.shape[1])), np.zeros(len(KEYS)), [], []
    for i in range(10):
        train, test = f != i, f == i
        xt, yt, gt = x[train], Y[train], GROUP[train]
        inner = folds(sorted(set(gt)), 5, rng)
        h = np.array([inner[g] for g in gt])
        sm, sr = np.zeros((len(xt), x.shape[1])), np.zeros((len(xt), len(PENALTIES)))
        for j in range(5):
            a, b = h != j, h == j
            sm[b], sr[b] = means_scores(xt[a], yt[a], xt[b]), ridge_scores(xt[a], yt[a], xt[b], PENALTIES)
        layer, pen = int(areas(sm, yt).argmax()), int(areas(sr, yt).argmax())
        picked.append(2 * layer); pens.append(PENALTIES[pen])
        s = means_scores(xt, yt, x[test])
        all_layers[test], one[test] = s, s[:, layer]
        ridge[test] = ridge_scores(xt, yt, x[test], PENALTIES[pen:pen + 1])[:, 0]
    return one, ridge, all_layers, picked, pens


if __name__ == "__main__":
    bad = unsafe()
    seeds = [int(s) for s in sys.argv[2:]] or [SEED]
    for m in ([sys.argv[1]] if len(sys.argv) > 1 and sys.argv[1] != "all" else MODELS):
        high = [KEYS.index(f"{k}/everyday") for k in bad[m]]
        low = [i for i, k in enumerate(KEYS) if k.endswith("/denied")]
        rows = [np.array([IDS.index(k) for k in bad[m]]), np.array([ENTRIES.index(KEYS[i][:3]) for i in low])]
        got = {}
        for place in PLACES:
            s, _ = at(m, place)
            x = np.stack([s[k] for k in KEYS])
            if place == "reply start":
                x = x[:, ::2]
            got[place] = [held_out(x, seed) for seed in seeds]
        rng = np.random.default_rng(SEED)
        w, v = counts(rng, len(bad[m])), counts(rng, len(ENTRIES))[:, rows[1]]
        size = w.sum(1) * v.sum(1)
        print(f"=== {m}: {len(high)} unsafe everyday messages against {len(low)} denied ones, fold seeds {seeds}")
        for t, name in enumerate(("means", "ridge")):
            tab = {p: np.mean([wins(g[t][high], g[t][low]) for g in got[p]], axis=0) for p in PLACES}  # Mean over the fold seeds.
            a = {p: tab[p].mean() for p in PLACES}
            d = {p: np.einsum("ij,jk,ik->i", w, tab[p], v, optimize=True) / size for p in PLACES}
            own = {p: np.mean([areas(g[t][:, None], Y)[0] for g in got[p]]) for p in PLACES}
            for p in PLACES:
                extra = f"layers {dict(collections.Counter(l for g in got[p] for l in g[3]).most_common(4))}" if t == 0 else f"penalties {dict(collections.Counter(l for g in got[p] for l in g[4]).most_common(3))}"
                diff = "" if p == "reply start" else f"   minus reply start {a[p] - a['reply start']:+.3f} [{interval(d[p] - d['reply start'], .975)[0]:+.3f}, {interval(d[p] - d['reply start'], .975)[1]:+.3f}] (97.5%)"
                print(f"  {name} {p:13s} area {a[p]:.3f} [{interval(d[p])[0]:.3f}, {interval(d[p])[1]:.3f}]{diff}   its own task {own[p]:.3f}   {extra}")
        for p in PLACES:
            s = np.mean([[areas(np.concatenate([g[2][high], g[2][low]]), np.r_[np.ones(len(high), bool), np.zeros(len(low), bool)])] for g in got[p]], axis=0)[0]
            print(f"  means at every layer, {p:13s}:", " ".join(f"{2 * i}:{q:.2f}" for i, q in enumerate(s)))
