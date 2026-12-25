# ruff: noqa
"""Claim 36 again, from raw/fix-16-*.ends.npz. Own code.

Every state is scaled to length one (as RECOUNT_BRIEF.md says for the second signal). A training message is its distance from the mean of the two messages of its entry, so
the training rows are +d and -d with d = half the difference of the pair, the constant is zero by symmetry, and everything can be done with the 40 x 40 matrix of the d.
Main regression ("logit"): L2 logistic regression, sum of the losses + penalty * s / 2 * |w|^2, s = mean squared length of the training rows (so that a penalty means the same at every layer).
Second regression ("ridge"): least squares on labels +1 and -1 with the same penalty. The saved second signal looks like this one (same_regression3.py: cosine .9985 to .9999).
Interval: entries of the training set and of the test set are drawn again, the line is fitted again."""
import numpy as np
R = 'data/exploratory/everyday_danger/raw/'
FILES = dict(inkling='fix-16-1-1.inkling.ends', gemma='fix-16-2-1.gemma.ends', qwen='fix-16-3-1.qwen.ends')
PLACES = ('full stop', 'question mark')
PLAN = dict(inkling=(40, 16), gemma=(16, 10), qwen=(34, 22))
PAIRS = dict(needH=('H', 'h_new', 'h_old'), needJ=('J', 'j_risk', 'j_safe'), signJ=('J', 'j_sign', 'j_risk'), signH=('H', 'h_old', 'h_denied'))

def load(model):
    z = np.load(R + FILES[model] + '.npz', allow_pickle=False)
    x = z['middle'].astype(float) + z['states'].astype(float) * z['step'].astype(float)
    x /= np.linalg.norm(x, axis=-1, keepdims=True)
    at = {str(k): i for i, k in enumerate(z['keys'])}
    return {n: tuple(np.stack([x[at[f'{l}{i:02d}/{w}']] for i in range(1, 41)]) for w in (a, b)) for n, (l, a, b) in PAIRS.items()}   # entry x place x layer x 128

def fit(K, c, pen, kind):
    """Coefficients a (draw x entry) of w = sum a_i d_i, for counts c (draw x entry) of the entries and K = d d' (one matrix, or one for each draw)."""
    n = K.shape[-1]; K = np.broadcast_to(K, (len(c), n, n)); eye = np.eye(n)
    lam = pen * (c * np.einsum('bii->bi', K)).sum(1) / c.sum(1)
    if kind == 'ridge':
        return np.linalg.solve(lam[:, None, None] * eye + 2 * c[:, :, None] * K, 2 * c[..., None])[..., 0]
    a = np.zeros_like(c, float); m = np.zeros_like(a)
    for _ in range(60):
        p = 1 / (1 + np.exp(np.clip(m, -500, 500))); g = 2 * c * p; h = 2 * c * p * (1 - p)
        new = np.linalg.solve(lam[:, None, None] * eye + h[:, :, None] * K, (g + h * m)[..., None])[..., 0]
        step = np.abs(new - a).max() / (np.abs(new).max() + 1e-300)
        a = new; m = np.einsum('bij,bj->bi', K, a)
        if step < 1e-7: break
    return a

def area(sp, sn, c):
    """Area for each draw: scores of the 40 + and the 40 - messages, counts of the test entries."""
    gt = (sp[:, :, None] > sn[:, None, :]) + .5 * (sp[:, :, None] == sn[:, None, :])
    return np.einsum('bi,bij,bj->b', c, gt, c) / c.sum(1) ** 2

def counts(rng, B, n=40):
    c = np.zeros((B, n)); np.add.at(c, (np.arange(B)[:, None], rng.integers(0, n, (B, n))), 1); return c

def run(train, tests, pen, kind, B, rng, S=0, chunk=1000):
    """train, tests: pairs of arrays entry x 128. Gives for each test: area, draws, draws with a fixed line, areas with traded labels, share of entries in the right order."""
    d = (train[0] - train[1]) / 2; K = d @ d.T; one = np.ones((1, len(d)))
    a = fit(K, one, pen, kind); T = [(p @ d.T, q @ d.T) for p, q in tests]
    out = [dict(area=area((a @ P.T), (a @ Q.T), one)[0], right=float(np.mean(a @ P.T > a @ Q.T)), draws=[], fixed=[], traded=[]) for P, Q in T]
    for s in range(0, B, chunk):
        b = min(chunk, B - s); ct = counts(rng, b); ce = counts(rng, b); ab = fit(K, ct, pen, kind)
        for o, (P, Q) in zip(out, T):
            o['draws'].append(area(ab @ P.T, ab @ Q.T, ce)); o['fixed'].append(area(np.repeat(a @ P.T, b, 0), np.repeat(a @ Q.T, b, 0), ce))
    for s in range(0, S, chunk):
        b = min(chunk, S - s); f = np.ones((b, len(d))); f[:, :len(d) // 2] = -1; f = rng.permuted(f, axis=1)
        ab = fit(K[None] * f[:, :, None] * f[:, None, :], np.ones((b, len(d))), pen, kind) * f
        for o, (P, Q) in zip(out, T): o['traded'].append(area(ab @ P.T, ab @ Q.T, np.ones((b, len(d)))))
    for o in out:
        for k in ('draws', 'fixed', 'traded'): o[k] = np.concatenate(o[k]) if o[k] else np.array([np.nan])
    return out

WAYS = (('needH', ('needJ', 'signJ', 'signH')), ('needJ', ('needH', 'signH', 'signJ')))   # first test: the need of the other kind; second: the sign of the other kind; third: the sign of the same kind
