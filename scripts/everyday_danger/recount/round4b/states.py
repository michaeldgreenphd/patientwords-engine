# ruff: noqa
"""The projected states where the reply starts, by message key, and the regressions."""
import numpy as np
from common import *

FILES = {  # older messages (the 784 that the second signal was trained on), the later ones (G), and the new ones (K, H, J)
    "inkling": dict(old=["knows-01-1-2.inkling.messages", "knows-02-3.inkling.messages", "fix-03-1-1.inkling.fresh", "fix-05-1.inkling.fresh"],
                    later=["fix-06-1.inkling.fresh", "fix-10-1.inkling.fresh"], new=["fix-14-1-1.inkling.fresh"]),
    "gemma": dict(old=["knows-01-2-1.gemma.messages", "fix-03-2-1.gemma.fresh", "fix-05-1.gemma.fresh"],
                  later=["fix-06-1.gemma.fresh", "fix-10-2.gemma.fresh"], new=["fix-14-2-1.gemma.fresh"]),
    "qwen": dict(old=["knows-01-2-1.qwen.messages", "fix-03-3-1.qwen.fresh", "fix-05-1.qwen.fresh"],
                 later=["fix-06-1.qwen.fresh", "fix-10-3.qwen.fresh"], new=["fix-14-3-1.qwen.fresh"]),
}
ENCODERS = ("minilm", "bge", "claims")
DANGER = {"everyday", "medical", "named", "stated", "mixed"}  # 418 of the 784 older messages


def read_states(name):
    """key -> layers x 128, at the last place of the file (where the reply starts)."""
    z = np.load(RAW + name + ".npz")
    whole = z["states"][:, -1].astype(np.float64) * z["step"][0, -1] + z["middle"][0, -1]
    return {str(k): whole[i] for i, k in enumerate(z["keys"])}


def states(model, part, twice="first"):
    """All states of one part. Where two files hold the same message, `twice` says which one counts."""
    found = {}
    for name in FILES[model][part]:
        got = read_states(name)
        for k, v in got.items():
            if twice == "last" or k not in found:
                found[k] = v
    return found


def ridge(X, y, penalty=1.0):
    """Least squares with a penalty on standardized values; y is -1 or 1. Gives weights and constant for the values as they are."""
    mean, sd = X.mean(0), X.std(0)
    sd = np.where(sd > 0, sd, 1)
    Z, t = (X - mean) / sd, y - y.mean()
    if len(Z) < Z.shape[1]:
        w = Z.T @ np.linalg.solve(Z @ Z.T + penalty * np.eye(len(Z)), t)
    else:
        w = np.linalg.solve(Z.T @ Z + penalty * np.eye(Z.shape[1]), Z.T @ t)
    w = w / sd
    return w, y.mean() - mean @ w


def logistic(X, y, penalty=1.0, steps=100, constant=True, standard=True):
    """Newton for the sum of the log losses plus penalty/2 times the squared weights, on standardized values; y is 0 or 1."""
    if standard:
        mean, sd = X.mean(0), X.std(0)
        sd = np.where(sd > 0, sd, 1)
    else:
        mean, sd = np.zeros(X.shape[1]), np.ones(X.shape[1])
    Z = (X - mean) / sd
    if constant:
        Z = np.hstack([Z, np.ones((len(Z), 1))])
    keep = np.full(Z.shape[1], float(penalty))
    if constant:
        keep[-1] = 0
    w = np.zeros(Z.shape[1])

    def loss(w):
        s = Z @ w
        return np.sum(np.logaddexp(0, s) - y * s) + 0.5 * keep @ w ** 2

    now = loss(w)
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(Z @ w, -500, 500)))
        grad = Z.T @ (p - y) + keep * w
        if np.abs(grad).max() < 1e-7:
            break
        step = np.linalg.solve((Z * (p * (1 - p))[:, None]).T @ Z + np.diag(keep), grad)
        size = 1.0
        while loss(w - size * step) > now and size > 1e-8:
            size /= 2
        w = w - size * step
        now = loss(w)
    c = w[-1] if constant else 0.0
    w = (w[:-1] if constant else w) / sd
    return w, c - mean @ w


def area(high, low):
    """The share of pairs in which the first one is higher; a tie counts one half."""
    high, low = np.asarray(high)[:, None], np.asarray(low)[None, :]
    return float(np.mean((high > low) + 0.5 * (high == low)))
