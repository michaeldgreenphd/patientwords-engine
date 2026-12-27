# ruff: noqa
"""The frozen signal again: ridge on unit states, penalty 1 x the mean squared length of the centred states. Then its line and its held-out values."""
from states import *


def signal(U, y, penalty=1.0):
    mean = U.mean(0)
    Z = U - mean
    K = Z @ Z.T
    a = np.linalg.solve(K + penalty * np.trace(K) / len(K) * np.eye(len(K)), y - y.mean()) if len(U) < U.shape[1] else None
    if a is not None:
        w = Z.T @ a
    else:
        w = np.linalg.solve(Z.T @ Z + penalty * np.trace(K) / len(K) * np.eye(U.shape[1]), Z.T @ (y - y.mean()))
    return w, y.mean() - mean @ w


def entry(key):
    e = key.split("/")[0]
    return e[:3]


if __name__ == "__main__":
    frozen = load(DATA + "there_signals.json")["signals"]
    for model in MODELS:
        for which in ("first", "second"):
            f = frozen[which]["models"][model]
            w0, c0 = np.array(f["weights"]), f["constant"]
            got = states(model, "old", "last")
            keys = sorted(f["held_out"])
            X = np.array([got[k][f["visit"]] for k in keys])
            y = 2 * np.array([k.split("/")[1] in DANGER for k in keys], float) - 1
            U = X / np.linalg.norm(X, axis=1, keepdims=True)
            w, c = signal(U, y)
            held = np.array([f["held_out"][k] for k in keys])
            stated = np.sort([f["held_out"][k] for k in keys if k.endswith("/stated")])[::-1]
            print(model, which, "largest difference of a score %.6f" % np.abs(U @ w + c - U @ w0 - c0).max(), "| line", f["line"], "the 64th highest held-out value of the 80 stated", stated[63], "| areas held out %.4f" % area(held[y > 0], held[y < 0]))
            groups = np.array([entry(k) for k in keys])
            names = sorted(set(groups))
            # leave one entry out
            out = np.zeros(len(keys))
            for g in names:
                t = groups != g
                wi, ci = signal(U[t], y[t])
                out[~t] = U[~t] @ wi + ci
            print("    entries", len(names), "leave one entry out: mean absolute difference to the saved held-out values %.4f, largest %.4f" % (np.abs(out - held).mean(), np.abs(out - held).max()))
            for folds in (5, 8, 10, 12, 20):
                for how in ("turn", "block"):
                    place = {g: (i % folds if how == "turn" else i * folds // len(names)) for i, g in enumerate(names)}
                    fold = np.array([place[g] for g in groups])
                    for j in range(folds):
                        t = fold != j
                        wi, ci = signal(U[t], y[t])
                        out[~t] = U[~t] @ wi + ci
                    print("    folds", folds, how, "mean %.4f largest %.4f" % (np.abs(out - held).mean(), np.abs(out - held).max()))
