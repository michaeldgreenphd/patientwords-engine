# ruff: noqa
"""Beside claim 29: the labels traded in half of the training entries, drawn by lot. What do lines give that know nothing of the need or the sign?"""
from lines import *


def fit_signs(high, low, signs, way):
    """Like `fit`, one line for every row of signs (-1: the two messages of the entry trade places)."""
    out = []
    for s in signs:
        z = (high - low) / 2 * s[:, None]
        out.append(fit(z, -z, np.ones((1, len(z))), way)[0])
    return np.array(out)


for model in MODELS:
    vectors = {k: v[VISIT[model]] for k, v in states(model, "new").items()}
    for way in ("logistic", "as the signal"):
        data = blocks({k: unit(v) for k, v in vectors.items()} if way == "as the signal" else vectors)
        rng = np.random.default_rng(20261225)
        times = 1000
        signs = {s: np.array([rng.permutation(np.repeat([1.0, -1.0], 20)) for _ in range(times)]) for s in "HJ"}
        real, lot = {}, {}
        for a, b, t, u in CELLS:
            one = np.ones((times, 40))
            real[a, b, t, u] = areas(fit(*data[a][b], np.ones((1, 40)), way), *data[t][u], np.ones((1, 40)))[0]
            if u == "need":
                w = fit_signs(*data[a][b], signs[a], way)
            lot[a, b, t, u] = areas(w, *data[t][u], one)[0]
        r, p = parts(real), parts(lot)
        print(f"{model}, {way}")
        for name, zero in (("a", .5), ("b", .5), ("c", 0)):
            for i, (x, y) in enumerate(zip(r[name], p[name])):
                print(f"   ({name}) {['H>J', 'J>H'][i] if name != 'c' else 'same minus cross'}: true labels {x[0]:.3f}; by lot mean {y.mean():.3f}, 95% of the lots {np.percentile(y, 2.5):.3f} to {np.percentile(y, 97.5):.3f}; share of lots at least as high {np.mean(y >= x[0] - 1e-12):.3f}")
        for name in "ab":
            least = min(x[0] for x in r[name])
            print(f"   ({name}) both areas at least {least:.3f} by lot: {np.mean(np.minimum(*p[name]) >= least - 1e-12):.3f}")
