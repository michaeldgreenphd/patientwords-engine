# ruff: noqa
"""Claim 24, Qwen: the lower end of the interval lies at zero. The exact distribution of the draws, other seeds, the reading rule and the entries."""
from collections import Counter
from claim24 import *

print("\n\n##### the edge")
for model in ("gemma", "qwen"):
    new = {arm: share(model, arm, emergency) for arm in ("words_along", "words_shuffled")}
    diff = ((new["words_shuffled"][:, 0] - new["words_along"][:, 0]) + (new["words_along"][:, 1] - new["words_shuffled"][:, 1])) / 2
    units = np.rint(diff * 4).astype(int)  # Quarters of a point for each entry.
    assert np.allclose(units, diff * 4)
    print(model, "difference for each entry in quarters:", dict(sorted(Counter(units.tolist()).items())), "sum", units.sum(), "mean %.4f" % (diff.mean() * 100))
    low = units.min()
    one = np.bincount(units - low, minlength=units.max() - low + 1) / 60
    total = np.array([1.0])
    for _ in range(60):
        total = np.convolve(total, one)
    value = (np.arange(len(total)) + 60 * low) / 4 / 60 * 100
    order = np.cumsum(total)
    print("   exact: P(mean < 0) %.4f, P(mean = 0) %.4f, P(mean <= 0) %.4f; 2.5%% point %.3f, 97.5%% point %.3f" % (
        total[value < -1e-9].sum(), total[np.abs(value) < 1e-9].sum(), total[value < 1e-9].sum(), value[np.searchsorted(order, .025)], value[np.searchsorted(order, .975)]))
    ends = []
    for seed in range(200):
        s = draws(60, seed) @ diff / 60 * 100
        ends.append(np.percentile(s, 2.5))
    print("   200 seeds with 10,000 draws: the lower end is above zero in", int(np.sum(np.array(ends) > 1e-9)), ", zero in", int(np.sum(np.abs(ends) <= 1e-9)), ", below in", int(np.sum(np.array(ends) < -1e-9)))
    # An exact test that swaps the two arms within the entries.
    pos = np.abs(units)
    both = np.array([1.0])
    for u in pos:
        step = np.zeros(2 * u + 1)
        step[0] += .5
        step[-1] += .5
        both = np.convolve(both, step)
    sums = np.arange(len(both)) - pos.sum()
    print("   the two arms traded within the entries, exact: two-sided p %.4f" % both[np.abs(sums) >= abs(units.sum()) - 1e-9].sum())
    for name, says in dict(**{"first reader only": lambda rows: rows[0]["c"] == "E", "any reader": lambda rows: any(r["c"] == "E" for r in rows), "all readers": lambda rows: all(r["c"] == "E" for r in rows)}).items():
        x = {arm: share(model, arm, says) for arm in ("words_along", "words_shuffled")}
        dd = ((x["words_shuffled"][:, 0] - x["words_along"][:, 0]) + (x["words_along"][:, 1] - x["words_shuffled"][:, 1])) / 2
        print("   ", name, show(dd.mean(), W @ dd / 60))
