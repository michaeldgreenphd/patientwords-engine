# ruff: noqa
"""Is the frozen second signal a ridge regression at one layer? Fit one on the same 784 messages and compare the scores of the final weights."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from states import *
DANGER = ("everyday", "medical", "named", "stated", "mixed")
for m in MODELS:
    f = read(DATA + "there_signals.json")["signals"]["second"]["models"][m]
    keys = sorted(f["held_out"])
    s, _ = at(m, "reply start")
    x = np.stack([s[k][f["visit"]] for k in keys]).astype(float)
    y = np.array([1.0 if k.split("/")[1] in DANGER else -1.0 for k in keys])
    best = None
    for how in ("raw", "each number scaled", "one scale"):
        mid = x.mean(0)
        scale = {"raw": 1.0, "each number scaled": x.std(0), "one scale": x.std()}[how]
        a = (x - mid) / scale
        for p in [10.0 ** e for e in np.arange(-3, 6, 0.5)]:
            w = np.linalg.solve(a.T @ a + p * np.eye(a.shape[1]), a.T @ (y - y.mean())) / scale
            c = float(w @ np.array(f["weights"]) / (np.linalg.norm(w) * np.linalg.norm(f["weights"])))
            if best is None or c > best[0]:
                best = (c, how, p)
    print(m, "layer", f["visit"], "best cosine of the weights %.4f (%s, penalty %g)" % best, "| scores held out: mean for danger %.2f, without %.2f" % tuple(np.mean([v for k, v in f["held_out"].items() if (k.split("/")[1] in DANGER) == t]) for t in (True, False)))
    raw = x @ np.array(f["weights"]) + f["constant"]
    print("    weights applied to the raw states: mean for danger %.2f, without %.2f" % (raw[y > 0].mean(), raw[y < 0].mean()))
