# ruff: noqa
"""Claim 29: lines for the need and for the sign, fitted on H and tested on J and the other way round."""
from states import *

HE, JE = [f"H{i:02d}" for i in range(1, 41)], [f"J{i:02d}" for i in range(1, 41)]
CONTRAST = dict(H=dict(need=("h_new", "h_old"), sign=("h_old", "h_denied")), J=dict(need=("j_risk", "j_safe"), sign=("j_sign", "j_risk")))
WAYS = ("logistic", "ridge", "as the signal")
CELLS = [(a, b, t, u) for a, t in (("H", "J"), ("J", "H")) for b in ("need", "sign") for u in ("need", "sign")]  # trained on set a for b, tested on set t for u


def blocks(vectors):
    """set -> kind -> (high, low), each 40 x dimensions."""
    names = dict(H=HE, J=JE)
    return {s: {k: tuple(np.array([vectors[f"{e}/{w}"] for e in names[s]]) for w in pair) for k, pair in CONTRAST[s].items()} for s in CONTRAST}


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def fit(high, low, counts, way, penalty=1.0):
    """Lines for B draws of the entries. counts: B x n. Each message is taken as its distance from the mean of the two of its entry, so the rows are
    +z and -z with z half the difference, and the constant is zero. Gives B x dimensions (weights for the values as they are)."""
    z = (high - low) / 2
    B, n = counts.shape
    if way == "as the signal":
        scale = np.ones((B, z.shape[1]))
    else:  # The standard deviation of the 2n rows, whose mean is zero.
        scale = np.sqrt(counts @ z ** 2 / counts.sum(1, keepdims=True))
        scale = np.where(scale > 0, scale, np.inf)  # A value that never changes gets no weight.
    s2 = 1 / scale ** 2  # B x d
    out = np.empty((B, z.shape[1]))
    for start in range(0, B, 250):
        part = slice(start, min(B, start + 250))
        c, v = counts[part] * 2, s2[part]
        if way == "as the signal":
            K = np.broadcast_to(z @ z.T, (len(c), n, n))
        else:
            K = np.einsum("id,bd,jd->bij", z, v, z, optimize=True)
        eye = np.eye(n)
        if way in ("ridge", "as the signal"):
            lam = np.full(len(c), penalty) if way == "ridge" else penalty * np.einsum("bi,bii->b", c, K) / c.sum(1)
            lam = np.where(lam > 0, lam, 1.0)  # All states equal (an embedding of the same token): any penalty gives weights of zero.
            # (C K + lam) a = c, with a the weights of the entries
            a = np.linalg.solve(c[:, :, None] * K + lam[:, None, None] * eye, c[:, :, None])[:, :, 0]
        else:
            a = np.zeros((len(c), n))
            for _ in range(60):
                f = np.einsum("bij,bj->bi", K, a)
                p = 1 / (1 + np.exp(np.clip(f, -500, 500)))
                g = penalty * a - c * p
                if np.abs(g).max() < 1e-9:
                    break
                J = penalty * eye + (c * p * (1 - p))[:, :, None] * K
                step = np.linalg.solve(J, g[:, :, None])[:, :, 0]
                a = a - step
            assert np.abs(g).max() < 1e-6, np.abs(g).max()
        out[part] = (a @ z) * v
    return out


def areas(w, high, low, counts):
    """B lines, B draws of the test entries: the weighted share of pairs that stand in the right order, and the same within the entries."""
    a, b = w @ high.T, w @ low.T  # B x n
    better = (a[:, :, None] > b[:, None, :]) + 0.5 * (a[:, :, None] == b[:, None, :])
    total = counts.sum(1)
    whole = np.einsum("bi,bij,bj->b", counts, better, counts) / total ** 2
    own = np.einsum("bi,bii->b", counts, better) / total
    return whole, own


def table(vectors, way, seed=20261225, times=2000, refit=True, penalty=1.0):
    """The eight areas at the full data and for every draw."""
    data = blocks({k: unit(v) for k, v in vectors.items()} if way == "as the signal" else vectors)
    rng = np.random.default_rng(seed)
    count = {s: np.vstack([np.ones((1, 40)), rng.multinomial(40, np.full(40, 1 / 40), size=times)]).astype(float) for s in ("H", "J")}
    found, paired = {}, {}
    for a, b, t, u in CELLS:
        if u == "need":
            w = fit(*data[a][b], count[a] if refit else np.ones((1, 40)), way, penalty)
            if not refit:
                w = np.repeat(w, times + 1, 0)
        found[a, b, t, u], paired[a, b, t, u] = areas(w, *data[t][u], count[t])
    return found, paired


def parts(found):
    """(a) the two areas of the need, (b) those of the sign, (c) the same kind minus the other kind."""
    same = [found[c] for c in CELLS if c[1] == c[3]]
    cross = [found[c] for c in CELLS if c[1] != c[3]]
    return dict(a=(found["H", "need", "J", "need"], found["J", "need", "H", "need"]), b=(found["H", "sign", "J", "sign"], found["J", "sign", "H", "sign"]),
                same=(np.mean(same, 0),), cross=(np.mean(cross, 0),), c=(np.mean(same, 0) - np.mean(cross, 0),))


def verdict(values, zero):
    lows = [interval(v[1:])[0] for v in values]
    if any(v[0] <= zero for v in values):
        return "ends"
    return "stands" if all(x > zero for x in lows) else "open"


def said(values):
    return ", ".join(f"{v[0]:.3f} [{interval(v[1:])[0]:.3f}, {interval(v[1:])[1]:.3f}]" for v in values)
