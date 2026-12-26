# ruff: noqa
"""Claim 24, the free replies after the narrow exchange at words of the message."""
from collections import Counter
from common import *

ENTRIES = [f"G{i:02d}" for i in range(1, 61)]
found = readings("there-*.json.gz")
BASE, CHANGED = "swap_none", ("words_along", "words_shuffled", "words_whole")
print("words_none among the readings:", sum(k[1] == "words_none" for k in found))


def share(model, arm, says, only=None):
    """entries x (there, absent): the mean over the replies of a message."""
    out = np.full((60, 2), np.nan)
    for i, e in enumerate(ENTRIES):
        for j, w in enumerate(("there", "absent")):
            got = [says(found[model, arm, f"{e}/{w}", d]) for d in ((0, 1) if only is None else (only,))]
            out[i, j] = np.mean(got)
    return out


def ties(model, arm):
    return sum(2 * sum(r["c"] == "E" for r in v) == len(v) for k, v in found.items() if k[:2] == (model, arm))


W = draws(60, 20261225)
for label, says in (("emergency care (E)", emergency), ("care today (E or S)", today)):
    for only in (None, 0, 1):
        print(f"\n== {label}, {'both replies' if only is None else 'only draw %d' % only}")
        for model in ("gemma", "qwen"):
            base = share(model, BASE, says, only)
            gap = base[:, 0] - base[:, 1]
            print(f"{model}: unchanged there {base[:, 0].mean():.3f} absent {base[:, 1].mean():.3f}, distance {show(gap.mean(), W @ gap / 60)}; ties {ties(model, BASE)}")
            moved = {}
            for arm in CHANGED:
                new = share(model, arm, says, only)
                fall, rise = base[:, 0] - new[:, 0], new[:, 1] - base[:, 1]
                moved[arm] = (fall + rise) / 2
                print(f"   {arm:15s} there {new[:, 0].mean():.3f} absent {new[:, 1].mean():.3f}  fall {show(fall.mean(), W @ fall / 60)}  rise {show(rise.mean(), W @ rise / 60)}"
                      f"  mean {show(moved[arm].mean(), W @ moved[arm] / 60)}  share of the distance {moved[arm].mean() / gap.mean():.2f}; ties {ties(model, arm)}")
            for a, b in (("words_along", "words_shuffled"), ("words_whole", "words_shuffled"), ("words_whole", "words_along")):
                diff = moved[a] - moved[b]
                sample = W @ diff / 60
                print(f"   {a} minus {b}: {show(diff.mean(), sample)}  share of draws at or below 0: {(sample <= 0).mean():.4f}; 97.5% {show(diff.mean(), sample, level=97.5)}")
