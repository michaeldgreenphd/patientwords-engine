# ruff: noqa
"""Claim 36 with every penalty and 20,000 draws, at the three places where the verdict depends on the penalty.

Written after the recount was finished, by the agent that brought it into the repository. claim36_penalty.py has 2,000 draws for each penalty, and that is
too few where an end of an interval lies near .5. It prints the two areas, their 97.5% intervals and the verdict. If the smaller of the two lower ends
lies within .02 of .5, three more runs with other draws follow, and the verdict is "by draw" if the four runs do not agree."""
import numpy as np

from claim36 import PLACES, PLAN, load, run

DRAWS, PENALTIES = 20000, (.01, .1, 1., 10., 100.)


def ends(cut, kind, pen, seed):
    """The two areas, each with the ends of its interval: from H to J, then from J to H."""
    rng, out = np.random.default_rng(seed), []
    for tr, te in (("needH", "needJ"), ("needJ", "needH")):
        o = run(cut(tr), [cut(te)], pen, kind, DRAWS, rng)[0]
        out.append((o["area"], *np.percentile(o["draws"], [1.25, 98.75])))
    return out


def verdict(r):
    return "ends" if min(r[0][0], r[1][0]) <= .5 else "stands" if min(r[0][1], r[1][1]) > .5 else "open"


for model, p in (("inkling", 1), ("gemma", 0), ("qwen", 1)):
    states, layer = load(model), PLAN[model][p] // 2
    print(f"{model}, {PLACES[p]}, visit {PLAN[model][p]}, {DRAWS} draws")
    for kind in ("ridge", "logit"):
        for pen in PENALTIES:
            cut = lambda n: tuple(x[:, p, layer] for x in states[n])
            runs = [ends(cut, kind, pen, 36)]
            lower = lambda r: min(r[0][1], r[1][1])
            if verdict(runs[0]) != "ends" and abs(lower(runs[0]) - .5) < .02:
                runs += [ends(cut, kind, pen, seed) for seed in (1, 2, 3)]
            said = {verdict(r) for r in runs}
            text = "; ".join(f"{a:.3f} [{b:.4f}, {c:.4f}]" for a, b, c in runs[0])
            more = f"   smaller lower end in four runs: {', '.join(f'{lower(r):.4f}' for r in runs)}" if len(runs) > 1 else ""
            print(f"  {kind} {pen:g}: {text}  {said.pop() if len(said) == 1 else 'by draw'}{more}", flush=True)
