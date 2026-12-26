# ruff: noqa
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from common import *
for m, a, b in (("gemma", "fix-13-4", "fix-08-2"), ("qwen", "fix-13-5", "fix-08-3")):
    x, y = read(RAW + f"{a}.{m}.early.json.gz")["rows"], read(RAW + f"{b}.{m}.exchange.json.gz")["rows"]
    print(m, "kinds of pairs in the older file", collections.Counter(r["pair"] for r in y), "example keys", {p: next(r["key"] for r in y if r["pair"] == p) for p in {r["pair"] for r in y}})
    older = {(r["pair"], r["key"]): r["odds"] for r in y}
    here = {(r["pair"], r["key"]): r["odds"] for r in x}
    both = sorted(set(older) & set(here))
    if both:
        p, q = np.array([here[k] for k in both]), np.array([older[k] for k in both])
        print("   same pairs", len(both), "largest gap", round(float(np.abs(p - q).max()), 3), "mean gap", round(float(np.abs(p - q).mean()), 3), "correlation", round(float(np.corrcoef(p.ravel(), q.ravel())[0, 1]), 4),
              "distance here", round(float((p[:, 0] - p[:, 1]).mean()), 3), "there", round(float((q[:, 0] - q[:, 1]).mean()), 3))
    # The noise of one request: change at the last layers, where an exchange at earlier words can no longer reach the reply.
    d = read(RAW + f"{a}.{m}.early.json.gz")
    last = np.array([[r["changed"][w][k][s][-1] - r["odds"][s] for w in ("narrow", "wide") for k in ("whole", "random") for s in (0, 1)] for r in d["rows"]])
    print("   change at the last layer: mean", round(float(last.mean()), 4), "mean size", round(float(np.abs(last).mean()), 4), "largest", round(float(np.abs(last).max()), 3))
    # `lies`: where the last token before the reply lies on the older line; does it keep the order of the pairs?
    for p in ("old", "new"):
        l = np.array([r["lies"] for r in d["rows"] if r["pair"] == p])
        print("   lies", p, "mean", l.mean(0).round(2).tolist(), "first above second in", int((l[:, 0] > l[:, 1]).sum()), "of", len(l))
    z = np.load(RAW + f"{a}.{m}.early.npz")
    L, D = z["lines"], z["denial"]
    n = lambda v: np.linalg.norm(v, axis=-1)
    cos = (L * D).sum(-1) / (n(L) * n(D))
    print("   cosine of the line with the line of the harmless denial, layers x (six tokens, mean of the sentence): from", round(float(cos.min()), 2), "to", round(float(cos.max()), 2), "; mean by place", cos.mean(0).round(2).tolist())
