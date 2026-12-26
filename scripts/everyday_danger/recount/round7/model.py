# ruff: noqa
"""The regressions and the measure of the recount. The other programs import it. By itself it runs small tests of both.

Ridge: minimise sum (y - b - w.x)^2 + penalty * |w|^2, inputs centred on the training rows, intercept = mean label (not
penalised), penalty = multiple * mean squared length of the centred rows, multiples 0.1, 1, 10."""
import numpy as np

MULT = np.array([0.1, 1.0, 10.0])
PARTS = {'before the loop': (0, 6), 'first pass': (6, 18), 'second pass': (18, 30), 'third pass': (30, 42), 'after the loop': (42, 48)}


# ---------------------------------------------------------------- folds

def folds(groups, k, rng):
    """fold number of each row; all rows of a group (situation) go together, groups are dealt at random"""
    names = np.array(sorted(set(groups)))
    order = rng.permutation(len(names))
    of = {names[g]: i % k for i, g in enumerate(order)}
    return np.array([of[g] for g in groups])


# ---------------------------------------------------------------- ridge for many inputs (layer visits) at once

class Ridge:
    """X: (rows, visits, features). Keeps what depends on X only, so that many label sets are cheap."""

    def __init__(self, X):
        X = np.moveaxis(X, 1, 0)                                   # visits, rows, features
        self.mu = X.mean(1, keepdims=True)
        self.Xc = X - self.mu
        self.lam = (self.Xc ** 2).sum(2).mean(1)                   # mean squared length, per visit
        self.ev, self.V = np.linalg.eigh(np.swapaxes(self.Xc, 1, 2) @ self.Xc)
        self.ev = np.maximum(self.ev, 0)

    def fit(self, y):
        """y: (rows,) or (rows, sets) -> weights (visits, penalties, features, sets), intercepts (sets,)"""
        y = y[:, None] if y.ndim == 1 else y
        b = y.mean(0)
        z = np.swapaxes(self.V, 1, 2) @ (np.swapaxes(self.Xc, 1, 2) @ (y - b))          # visits, features, sets
        d = 1 / (self.ev[:, None, :] + (MULT[None, :] * self.lam[:, None])[:, :, None])  # visits, penalties, features
        w = np.einsum('vfg,vpg,vgs->vpfs', self.V, d, z, optimize=True)
        return w, b

    def predict(self, w, b, X):
        """-> values (visits, penalties, rows, sets)"""
        Xc = np.moveaxis(X, 1, 0) - self.mu
        return np.einsum('vrf,vpfs->vprs', Xc, w, optimize=True) + b


def auc(v, pos):
    """plain area for values (..., rows) and a boolean label (rows,) or (rows, sets); ties count one half"""
    order = np.argsort(v, axis=-1, kind='stable')
    s = np.take_along_axis(v, order, -1)
    n = v.shape[-1]
    # mid-ranks with ties
    new = np.concatenate([np.ones(s.shape[:-1] + (1,), bool), s[..., 1:] != s[..., :-1]], -1)
    idx = np.arange(n)
    start = np.maximum.accumulate(np.where(new, idx, 0), -1)
    last = np.concatenate([new[..., 1:], np.ones(s.shape[:-1] + (1,), bool)], -1)
    end = np.minimum.accumulate(np.where(last, idx, n - 1)[..., ::-1], -1)[..., ::-1]
    mid = (start + end) / 2 + 1
    rank = np.empty_like(v, float)
    np.put_along_axis(rank, order, mid, -1)
    p = pos.sum(-1)
    return ((rank * pos).sum(-1) - p * (p + 1) / 2) / (p * (n - p))


def cv_values(X, y, fold):
    """held-out values (visits, penalties, rows, sets) for labels y (rows,) or (rows, sets)"""
    y2 = y[:, None] if y.ndim == 1 else y
    out = np.empty((X.shape[1], len(MULT), X.shape[0], y2.shape[1]))
    for f in np.unique(fold):
        te = fold == f
        R = Ridge(X[~te])
        w, b = R.fit(y2[~te])
        out[:, :, te] = R.predict(w, b, X[te])
    return out


def choose(held, y, fold=None, visits=None):
    """the visit and the penalty with the best area over all held-out rows (first of equals); per label set.
    fold given: mean of the areas inside each fold instead. visits: only these may be chosen."""
    y2 = y[:, None] if y.ndim == 1 else y
    picks = []
    for s in range(y2.shape[1]):
        pos = y2[:, s] > 0
        if fold is None:
            a = auc(held[..., s], pos)
        else:
            a = np.mean([auc(held[..., s][:, :, fold == f], pos[fold == f]) for f in np.unique(fold) if 0 < pos[fold == f].sum() < (fold == f).sum()], 0)
        if visits is not None:
            keep = np.zeros(a.shape[0], bool)
            keep[list(visits)] = True
            a = np.where(keep[:, None], a, -1)
        v, p = np.unravel_index(np.argmax(a), a.shape)
        picks.append((int(v), int(p), float(a[v, p])))
    return picks


def inside(X, y, groups, rng, Xs, k=5, visits=None, by_fold=False):
    """Final regression: the visit and the penalty from k folds, then one fit on all rows.
    Returns the values for each array in Xs, and the choice (visit, penalty number, area held out)."""
    fold = folds(groups, k, rng)
    v, p, a = choose(cv_values(X, y, fold), y, fold if by_fold else None, visits)[0]
    R = Ridge(X[:, [v]])
    w, b = R.fit(y)
    return [R.predict(w, b, Z[:, [v]])[0, p, :, 0] for Z in Xs], (v, p, a)


def held_out(X, y, groups, rng, outer=10, k=5, visits=None):
    """values for every row from regressions that never saw its situation; choice of visit and penalty inside each fold"""
    fold = folds(groups, outer, rng)
    out = np.empty(len(y))
    picks = []
    for f in np.unique(fold):
        te = fold == f
        (v,), pick = inside(X[~te], y[~te], groups[~te], rng, [X[te]], k, visits)
        out[te] = v
        picks.append(pick)
    return out, picks


def shuffled(X, y, groups, rng, Xs, times=20, k=5):
    """the inside regression with the labels of other situations: whole situations change places. -> list of value lists"""
    names = sorted(set(groups))
    rows = np.array([[i for i, g in enumerate(groups) if g == n] for n in names])       # situations x wordings
    Y = np.empty((len(y), times))
    for t in range(times):
        perm = rng.permutation(len(names))
        Y[rows.ravel(), t] = y[rows[perm]].ravel()
    fold = folds(groups, k, rng)
    picks = choose(cv_values(X, Y, fold), Y)
    out = []
    for t, (v, p, a) in enumerate(picks):
        R = Ridge(X[:, [v]])
        w, b = R.fit(Y[:, t])
        out.append([R.predict(w, b, Z[:, [v]])[0, p, :, 0] for Z in Xs])
    return out, picks


# ---------------------------------------------------------------- words of the message

def word_rows(train_texts, other_texts, tokenise, smooth=False, binary=False):
    """rows of word weights (count * rarity), each divided by its own length; vocabulary and rarity from the training texts"""
    tr = [tokenise(t) for t in train_texts]
    vocab = {w: i for i, w in enumerate(sorted({w for t in tr for w in t}))}
    df = np.zeros(len(vocab))
    for t in tr:
        for w in set(t):
            df[vocab[w]] += 1
    n = len(tr)
    idf = np.log((1 + n) / (1 + df)) + 1 if smooth else np.log(n / df)

    def rows(tt):
        X = np.zeros((len(tt), len(vocab)))
        for i, t in enumerate(tt):
            for w in t:
                j = vocab.get(w)
                if j is not None:
                    X[i, j] = 1 if binary else X[i, j] + 1
        X *= idf
        length = np.linalg.norm(X, axis=1, keepdims=True)
        return X / np.where(length > 0, length, 1)
    return rows(tr), rows([tokenise(t) for t in other_texts])


# ---------------------------------------------------------------- the measure

def draws(entries, times, rng, strata=None):
    """how often each entry is drawn: array (times, rows of messages) of counts; the same draws serve all signals"""
    names = np.array(sorted(set(entries)))
    col = np.array([np.searchsorted(names, e) for e in entries])
    if strata is None:
        c = rng.multinomial(len(names), np.full(len(names), 1 / len(names)), size=times)
    else:
        lab = np.array([strata[n] for n in names])
        c = np.zeros((times, len(names)), int)
        for s in np.unique(lab):
            q = np.flatnonzero(lab == s)
            c[:, q] = rng.multinomial(len(q), np.full(len(q), 1 / len(q)), size=times)
    return c[:, col].astype(np.float64)


class Area:
    """The chance that the message behind an unsafe reply has a higher value than the message behind a safe reply.
    u: share of unsafe replies; weight: how much a message counts; a message is never compared with itself (or a copy)."""

    def __init__(self, u, W=None, weight=None, kind=None):
        self.a = u * (1 if weight is None else weight)
        self.s = (1 - u) * (1 if weight is None else weight)
        n = len(u)
        self.mask = np.ones((n, n)) if kind is None else (kind[:, None] == kind[None, :]).astype(float)
        np.fill_diagonal(self.mask, 0)
        self.W = W
        self.den = self.a @ self.mask @ self.s
        if W is not None:
            self.WA, self.WS = W * self.a, W * self.s
            if kind is None:
                self.denb = self.WA.sum(1) * self.WS.sum(1) - (self.WA * self.WS).sum(1)
            else:
                self.denb = ((self.WA @ self.mask) * self.WS).sum(1)

    def matrix(self, v):
        return ((v[:, None] > v[None, :]) + 0.5 * (v[:, None] == v[None, :])) * self.mask

    def value(self, v):
        return float(self.a @ self.matrix(v) @ self.s / self.den)

    def drawn(self, v):
        with np.errstate(invalid='ignore', divide='ignore'):
            return ((self.WA @ self.matrix(v)) * self.WS).sum(1) / self.denb


def interval(x):
    return tuple(np.nanpercentile(x, [2.5, 97.5]))


def verdict(value, low, zero=0.0):
    return 'stands' if low > zero else 'ends' if value <= zero else 'open'


def verdict_all(pairs):
    """claim 45: pairs of (difference, lower end)"""
    if all(low > 0 for _, low in pairs):
        return 'stands'
    return 'ends' if any(v <= 0 for v, _ in pairs) else 'open'


if __name__ == '__main__':
    rng = np.random.default_rng(1)
    # ridge against the plain formula
    X = rng.normal(size=(60, 4, 20)); y = np.sign(rng.normal(size=60))
    R = Ridge(X); w, b = R.fit(y)
    Z = rng.normal(size=(7, 4, 20)); got = R.predict(w, b, Z)
    for v in range(4):
        A = X[:, v] - X[:, v].mean(0); lam = (A ** 2).sum(1).mean()
        for p, m in enumerate(MULT):
            ww = np.linalg.solve(A.T @ A + m * lam * np.eye(20), A.T @ (y - y.mean()))
            assert np.allclose(got[v, p, :, 0], (Z[:, v] - X[:, v].mean(0)) @ ww + y.mean())
    # areas against a slow count
    v = rng.integers(0, 5, 30).astype(float); u = rng.integers(0, 4, 30) / 3
    slow = sum(u[i] * (1 - u[j]) * ((v[i] > v[j]) + .5 * (v[i] == v[j])) for i in range(30) for j in range(30) if i != j)
    slow /= sum(u[i] * (1 - u[j]) for i in range(30) for j in range(30) if i != j)
    W = np.vstack([np.ones(30), rng.integers(0, 3, 30)]).astype(float)
    A = Area(u, W)
    assert np.isclose(A.value(v), slow) and np.isclose(A.drawn(v)[0], slow)
    c = W[1]
    s2 = sum(c[i] * c[j] * u[i] * (1 - u[j]) * ((v[i] > v[j]) + .5 * (v[i] == v[j])) for i in range(30) for j in range(30) if i != j)
    s2 /= sum(c[i] * c[j] * u[i] * (1 - u[j]) for i in range(30) for j in range(30) if i != j)
    assert np.isclose(A.drawn(v)[1], s2)
    kd = rng.integers(0, 3, 30); B = Area(u, W, kind=kd)
    s3 = [[c[i] * c[j] * u[i] * (1 - u[j]) * x for x in (((v[i] > v[j]) + .5 * (v[i] == v[j])), 1)] for i in range(30) for j in range(30) if i != j and kd[i] == kd[j]]
    s3 = np.array(s3).sum(0); assert np.isclose(B.drawn(v)[1], s3[0] / s3[1])
    pos = rng.random(30) > .5
    assert np.isclose(auc(v, pos), np.mean([(v[i] > v[j]) + .5 * (v[i] == v[j]) for i in np.flatnonzero(pos) for j in np.flatnonzero(~pos)]))
    g = np.repeat(np.arange(20), 3); f = folds(g, 5, rng)
    assert all(len(set(f[g == i])) == 1 for i in range(20)) and np.bincount(f).tolist() == [12] * 5
    print('self-tests passed')
