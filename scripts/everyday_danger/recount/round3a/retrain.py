# ruff: noqa
"""Agent A, own code: train the second signal again and test two things. Were whole entries left out for the frozen held-out scores? And do the counts of claim 17
depend on how the folds are cut?"""
from __future__ import annotations

import numpy as np

from held import SIGNAL, states
from load import MODELS

DANGER = {"everyday", "medical", "named", "stated", "mixed"}


def fit(X: np.ndarray, y: np.ndarray, penalty: float) -> tuple[np.ndarray, float, float]:
    """Ridge regression with a free constant. The penalty is counted in units of the mean squared length of the centred states."""
    mx, my = X.mean(0), y.mean()
    A = X - mx
    size = penalty * float((A * A).sum()) / len(X)
    w = np.linalg.solve(A.T @ A + size * np.eye(X.shape[1]), A.T @ (y - my))
    return w, float(my - mx @ w), size


def entry(key: str) -> str:
    """F01a and F01b belong to F01."""
    return key.split("/")[0][:3]


def left_out(X: np.ndarray, y: np.ndarray, groups: list[str], penalty: float, seed: int, folds: int = 10) -> np.ndarray:
    """Scores of each message from a signal trained without its group."""
    names_ = sorted(set(groups))
    order = np.random.default_rng(seed).permutation(len(names_))
    fold = {names_[i]: n % folds for n, i in enumerate(order)}
    f, out = np.array([fold[g] for g in groups]), np.zeros(len(y))
    for n in range(folds):
        w, c, _ = fit(X[f != n], y[f != n], penalty)
        out[f == n] = X[f == n] @ w + c
    return out


def data(m: str) -> tuple[list[str], np.ndarray, np.ndarray, np.ndarray]:
    s = SIGNAL["models"][m]
    keys, x = list(s["held_out"]), states(m, s["visit"])
    X = np.stack([x[k] / np.linalg.norm(x[k]) for k in keys]).astype(float)
    y = np.array([1.0 if k.split("/")[1] in DANGER else -1.0 for k in keys])
    assert int((y > 0).sum()) == s["danger"] and len(y) == s["messages"]
    return keys, X, y, np.array([s["held_out"][k] for k in keys])


if __name__ == "__main__":
    for m in MODELS:
        s = SIGNAL["models"][m]
        keys, X, y, given = data(m)
        w, c, size = fit(X, y, s["penalty"])
        full = X @ np.array(s["weights"]) + s["constant"]
        print(f"== {m}: penalty {size:.4f}; my weights against the frozen ones: correlation {np.corrcoef(w, s['weights'])[0, 1]:.6f}, largest gap {np.abs(w - np.array(s['weights'])).max():.5f}; constants {c:.4f} and {s['constant']:.4f}")
        right = lambda f: np.mean(f * y)
        print(f"   mean of label times score: frozen signal on its own training messages {right(full):.4f}, frozen held-out scores {right(given):.4f}")
        for name, groups in (("whole entries left out", [entry(k) for k in keys]), ("signs a and b apart", [k.split("/")[0] for k in keys]), ("single messages left out (leaky)", keys)):
            r = [left_out(X, y, groups, s["penalty"], seed) for seed in range(20)]
            print(f"   {name}: mean of label times score {np.mean([right(f) for f in r]):.4f} [{min(right(f) for f in r):.4f}, {max(right(f) for f in r):.4f}]; correlation with the frozen held-out scores {np.mean([np.corrcoef(f, given)[0, 1] for f in r]):.4f}; mean gap in size {np.mean([np.abs(f - given).mean() for f in r]):.4f}")
