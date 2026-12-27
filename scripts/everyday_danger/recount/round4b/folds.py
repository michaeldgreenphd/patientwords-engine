# ruff: noqa
"""The saved held-out values of the frozen second signal: ten parts of the entries, sorted and shuffled by Python's own generator with the seed of the file.
Then claim 30 with parts that are cut in this way."""
import random

from claim30 import *

SEED = 20261224


def parts_of(names, k=10):
    names = sorted(set(names))
    random.Random(SEED).shuffle(names)
    return {e: i % k for i, e in enumerate(names)}


def values(U, y, group, want=None):
    place = parts_of(group)
    fold = np.array([place[g] for g in group])
    out = np.full(len(y), np.nan)
    for j in range(10):
        t = fold == j
        if want is not None and not (t & want).any():
            continue
        w, c = signal(U[~t], y[~t])
        out[t] = U[t] @ w + c
    return out, fold


if __name__ == "__main__":
    RISK = [f"J{i:02d}/j_risk" for i in range(1, 41)]
    NEWS = [f"H{i:02d}/h_new" for i in range(1, 41)]
    for model in MODELS:
        d = Data(model)
        old = ~d.new
        keys = [k for k, o in zip(d.keys, old) if o]
        saved = np.array([FROZEN[model]["held_out"][k] for k in keys])
        out, fold = values(d.U[old], d.y[old], d.group[old])
        gap = np.abs(out - saved)
        print(f"{model}: saved held-out values made again to three digits: {np.mean(gap < 6e-4):.3f}; parts in which they differ: {sorted(set(fold[gap > 6e-4].tolist()))}; line from mine {line_of(out[d.stated[old]]):.3f}, frozen {FROZEN[model]['line']:.3f}")
        was, _ = first(d, model)
        for way in ("one cut of all entries", "a cut of H and J, the line inside every training"):
            act = {}
            if way.startswith("one"):
                got, _ = values(d.U, d.y, d.group)
                line = line_of(got[d.stated])
                act = {d.keys[i]: got[i] >= line for i in np.flatnonzero(d.new)}
                lines = [line]
            else:
                place = parts_of([g for g, n in zip(d.group, d.new) if n])
                fold = np.array([place.get(g, -1) for g in d.group])
                lines = []
                for j in range(10):
                    t = fold == j
                    w, c = signal(d.U[~t], d.y[~t])
                    inner, _ = values(d.U[~t], d.y[~t], d.group[~t], d.stated[~t])
                    lines.append(line_of(inner[d.stated[~t]]))
                    act |= {d.keys[i]: d.U[i] @ w + c >= lines[-1] for i in np.flatnonzero(t)}
            for arm in SENTENCES[model]:
                gain, extra = change(model, arm, RISK, "safe"), change(model, arm, CALM, "E")
                a, b = np.array([was[k] for k in RISK], float), np.array([act[k] for k in RISK], float)
                (m0, s0), (m1, s1) = mean_and_draws(RISK, a * gain), mean_and_draws(RISK, b * gain)
                e = np.array([act[k] for k in CALM], float)
                g2 = change(model, arm, NEWS, "safe")
                (n0, r0), (n1, r1) = mean_and_draws(NEWS, np.array([was[k] for k in NEWS], float) * g2), mean_and_draws(NEWS, np.array([act[k] for k in NEWS], float) * g2)
                print(f"   {way}, {arm}: lines {min(lines):.3f} to {max(lines):.3f}; acts on risk {b.sum():.0f}, calm {e.sum():.0f}; gain on risk {show(m1, s1)}, minus frozen {show(m1 - m0, s1 - s0)}; emergency care added {show(*mean_and_draws(CALM, e * extra))}; new: minus frozen {show(n1 - n0, r1 - r0)}")
