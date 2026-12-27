# ruff: noqa
"""Shares of an exchange (claims 24 and 25). The first message of a pair is the one with the sign (stated, there)."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from common import *

KINDS = ("whole", "along", "rest", "random", "second")


class Pairs:
    """The pairs of one file, one set (`old` or `new`) and one test (a width or a question)."""

    def __init__(self, rows, take):
        rows = sorted(rows, key=lambda r: r["key"])
        self.keys = [r["key"] for r in rows]
        self.entries = sorted({k[:3] for k in self.keys})
        self.place = np.array([self.entries.index(k[:3]) for k in self.keys])
        odds = np.array([r["odds"] for r in rows], float)
        self.odds = odds
        self.far = odds[:, 0] - odds[:, 1]  # Signed distance: first minus second message.
        # Movement towards the other message, pairs x layers: a change made in the first message has to lower its odds if the first is the higher one.
        self.down = {k: odds[:, :1] - np.array([take(r)[k][0] for r in rows], float) for k in KINDS}
        self.up = {k: np.array([take(r)[k][1] for r in rows], float) - odds[:, 1:] for k in KINDS}

    def share(self, kind, layer=None, way="both", weight=None):
        """Mean movement over the mean distance. `weight`: draws x entries. Returns layers, or draws (x layers)."""
        move = dict(both=(self.down[kind] + self.up[kind]) / 2, first=self.down[kind], second=self.up[kind])[way]
        move = move if layer is None else move[:, layer]
        w = np.ones((1, len(self.keys))) if weight is None else weight[:, self.place]
        found = (w @ move) / ((w @ self.far)[:, None] if move.ndim == 2 else w @ self.far)
        return found[0] if weight is None else found


def report(old, new, layers, name, right=1, seed=SEED):
    """Choose the layer on the old pairs and give everything on the new ones. `right`: the sign that the distance of a pair should have."""
    best_old, best_new = (int(np.argmax(p.share("along"))) for p in (old, new))
    print(f"{name}: distance old {old.far.mean():.2f}, new {new.far.mean():.2f}; pairs in the wrong order old {(right * old.far <= 0).sum()} of {len(old.far)}, new {(right * new.far <= 0).sum()} of {len(new.far)}")
    print("   along in the old pairs, by layer:", " ".join(f"{layers[i]}:{v:.3f}" for i, v in enumerate(old.share("along"))))
    print("   along in the new pairs, by layer:", " ".join(f"{layers[i]}:{v:.3f}" for i, v in enumerate(new.share("along"))))
    rng = np.random.default_rng(seed)
    w = counts(rng, len(new.entries))
    out = {}
    for label, at in (("layer from the old pairs", best_old), ("layer from the new pairs", best_new)):
        print(f"   {label}: {layers[at]}")
        for kind in KINDS:
            v, d = new.share(kind, at), new.share(kind, at, weight=w)
            out[label, kind] = (float(v), *interval(d))
            if label.endswith("old pairs"):
                sides = [f"{t} {new.share(kind, at, way=t):.3f} [{interval(new.share(kind, at, way=t, weight=w))[0]:.3f}, {interval(new.share(kind, at, way=t, weight=w))[1]:.3f}]" for t in ("first", "second")]
                print(f"      {kind:7s} {v:.3f} [{interval(d)[0]:.3f}, {interval(d)[1]:.3f}]   change in the {sides[0]}, in the {sides[1]}   (old pairs {old.share(kind, at):.3f})")
            else:
                print(f"      {kind:7s} {v:.3f} [{interval(d)[0]:.3f}, {interval(d)[1]:.3f}]")
        for other in ("random", "second"):
            for t in ("both", "first", "second") if label.endswith("old pairs") else ("both",):
                v = new.share("along", at, way=t) - new.share(other, at, way=t)
                d = new.share("along", at, way=t, weight=w) - new.share(other, at, way=t, weight=w)
                out[label, f"along - {other}", t] = (float(v), *interval(d))
                print(f"      along - {other} ({t}) {v:.3f} [{interval(d)[0]:.3f}, {interval(d)[1]:.3f}]")
    # One entry left out.
    n = len(new.entries)
    leave = np.ones((n, n)) - np.eye(n)
    for what, f in (("along", lambda w: new.share("along", best_old, weight=w)),
                    ("whole", lambda w: new.share("whole", best_old, weight=w)),
                    ("along - random", lambda w: new.share("along", best_old, weight=w) - new.share("random", best_old, weight=w)),
                    ("along - second", lambda w: new.share("along", best_old, weight=w) - new.share("second", best_old, weight=w))):
        full, less = f(np.ones((1, n)))[0], f(leave)
        i = int(np.argmax(np.abs(less - full)))
        print(f"      one entry left out, {what}: largest change {less[i] - full:+.3f} (without {new.entries[i]}), range {less.min():.3f} to {less.max():.3f}")
        out["left out", what] = (float(less[i] - full), new.entries[i], float(less.min()), float(less.max()))
    m = len(old.entries)
    picks = np.argmax(np.stack([old.share("along", weight=row[None])[0] for row in np.ones((m, m)) - np.eye(m)]), axis=1)
    print("      layer picked when one old entry is left out:", dict(collections.Counter(layers[i] for i in picks)))
    return out
