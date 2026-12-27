# ruff: noqa
"""Is the state brought to unit length before the saved weights are applied? Checked on the 784 training messages:
at the optimum of a regression with penalty P, P * weights is the sum of (label - value) * state (least squares, labels 1 and -1)
or of (label - probability) * state (logistic). The version in which this holds is the one that was used."""
from common import *  # noqa: F403

SAVED = rd(D + "there_signals.json")["signals"]["second"]["models"]
FILES = dict(inkling=["knows-01-1-2", "knows-02-3", "fix-03-1-1", "fix-05-1"], gemma=["knows-01-2-1", "fix-03-2-1", "fix-05-1"], qwen=["knows-01-2-1", "fix-03-3-1", "fix-05-1"])
DANGER = {"everyday", "medical", "named", "stated", "mixed"}
for m in MODELS:
    s = SAVED[m]
    w, b, X = np.array(s["weights"]), s["constant"], {}
    for run in FILES[m]:
        for kind in ("messages", "fresh"):
            p = D + f"raw/{run}.{m}.{kind}.npz"
            if os.path.exists(p):
                z = np.load(p)
                place = 2 if kind == "messages" else 0
                x = z["middle"][:, place, s["visit"]].astype(float) + z["states"][:, place, s["visit"]].astype(float) * z["step"][:, place, s["visit"]].astype(float)
                for k, v in zip(z["keys"], x):
                    X.setdefault(str(k), v)
    keys = [k for k in s["held_out"] if k in X]
    A = np.array([X[k] for k in keys])
    y = np.array([k.split("/")[1] in DANGER for k in keys], float)
    norm = np.linalg.norm(A, axis=1)
    for name, Z in (("unit length", A / norm[:, None]), ("divided by the mean length", A / norm.mean())):
        z = Z @ w + b
        for kind, rest in (("least squares, labels 1 and -1", (2 * y - 1) - z), ("least squares, both labels weighted alike", ((2 * y - 1) - z) * np.where(y > 0, len(y) / 2 / y.sum(), len(y) / 2 / (1 - y).sum())), ("logistic", y - 1 / (1 + np.exp(-z)))):
            g = Z.T @ rest
            fit = np.dot(g, w) / np.dot(w, w)
            print(f"{m:8s} {len(keys)} {name:27s} {kind:42s} penalty {fit:.4f}  left over {np.linalg.norm(fit * w - g) / np.linalg.norm(fit * w):.4f}  sum of residuals {rest.sum():.3f}")
    # line: four of five of the stated messages among the held-out values
    st = sorted((v for k, v in s["held_out"].items() if k.endswith("/stated")), reverse=True)
    print("   line", s["line"], "64th of the held-out values of the stated messages", st[63], st[64])
