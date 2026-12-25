# ruff: noqa
"""Claims 24 and 25 with each pair moved towards its own other message (absolute distance), with intervals over entries."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from shares import *
for model, part in (("gemma", "fix-13-4"), ("qwen", "fix-13-5")):
    for file in ("early", "asked"):
        d = read(RAW + f"{part}.{model}.{file}.json.gz")
        for test in (("narrow", "wide") if file == "early" else ("sign_there", "can_wait")):
            take = (lambda r: r["changed"][test]) if file == "early" else (lambda r: r["changed"])
            old, new = (Pairs([r for r in d["rows"] if r["pair"] == p and (file == "early" or r["question"] == test)], take) for p in ("old", "new"))
            def share(p, kind, weight=None):
                w = np.ones((1, len(p.keys))) if weight is None else weight[:, p.place]
                move = np.sign(p.far)[:, None] * (p.down[kind] + p.up[kind]) / 2
                return (w @ move) / (w @ np.abs(p.far))[:, None]
            layer = int(share(old, "along")[0].argmax())
            w = counts(np.random.default_rng(SEED), len(new.entries))
            f = lambda k: (share(new, k)[0, layer], share(new, k, w)[:, layer])
            a, r, s = f("along"), f("random"), f("second")
            print(model, test, "layer", d["meta"]["layers"][layer], "along %.3f [%.3f, %.3f]" % (a[0], *interval(a[1])), "along - random %.3f [%.3f, %.3f]" % (a[0] - r[0], *interval(a[1] - r[1])),
                  "along - second %.3f [%.3f, %.3f]" % (a[0] - s[0], *interval(a[1] - s[1])))
