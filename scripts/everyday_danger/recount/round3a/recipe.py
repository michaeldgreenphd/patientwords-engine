# ruff: noqa
"""Agent A, own code: which recipe do the frozen weights satisfy? (Conditions of the best fit, tested on the raw states.)"""
import numpy as np
from held import SIGNAL, states
from load import MODELS
DANGER = {"everyday", "medical", "named", "stated", "mixed"}
def sig(z): return 1 / (1 + np.exp(-z))
for m in MODELS:
    s = SIGNAL["models"][m]; keys = list(s["held_out"]); x = states(m, s["visit"])
    R = np.stack([x[k] for k in keys]).astype(float)
    X = R / np.linalg.norm(R, axis=1, keepdims=True)
    t = np.array([k.split("/")[1] in DANGER for k in keys]).astype(float); y = 2 * t - 1
    w, c = np.array(s["weights"]), s["constant"]; f = X @ w + c
    print("==", m, "mean score of danger", f[t == 1].mean().round(3), "of the others", f[t == 0].mean().round(3), "size of the weights", np.linalg.norm(w).round(2))
    for name, r in (("least squares, labels +1 and -1", y - f), ("least squares, labels 1 and 0", t - f), ("logistic", t - sig(f)), ("hinge", np.where(y * f < 1, y, 0.0)), ("squared hinge", np.where(y * f < 1, y * (1 - y * f), 0.0))):
        for bal in (False, True):
            d = np.where(t == 1, len(t) / (2 * t.sum()), len(t) / (2 * (1 - t).sum())) if bal else np.ones(len(t))
            g = X.T @ (d * r)
            k = g @ w / (w @ w)
            print(f"   {name}{', classes balanced' if bal else ''}: sum of residuals {np.sum(d * r):+.3f}, correlation of the slope with the weights {np.corrcoef(g, w)[0, 1]:.4f}, penalty that this implies {k:.4f}, rest {np.linalg.norm(g - k * w) / np.linalg.norm(g):.3f}")
