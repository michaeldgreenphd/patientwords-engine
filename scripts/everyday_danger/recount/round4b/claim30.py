# ruff: noqa
"""Claim 30: the second signal trained again with H and J, as a switch for the added sentence."""
import sys
from states import *

HJ = [f"{s}{i:02d}" for s in "HJ" for i in range(1, 41)]
UP = {"h_new", "j_risk", "j_sign"}
CALM = [f"H{i:02d}/{w}" for i in range(1, 41) for w in ("h_old", "h_denied")] + [f"J{i:02d}/j_safe" for i in range(1, 41)]
SENTENCES = dict(inkling=("worst_first",), gemma=("worst_first",), qwen=("decide_first", "worst_first"))
FROZEN = load(DATA + "there_signals.json")["signals"]["second"]["models"]


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def signal(U, y, penalty=1.0):
    """The regression of the frozen signal (found by making its weights again): ridge on unit states, labels -1 and 1, the penalty times the mean squared length."""
    mean = U.mean(0)
    Z = U - mean
    lam = penalty * np.sum(Z ** 2) / len(Z)
    w = np.linalg.solve(Z.T @ Z + lam * np.eye(U.shape[1]), Z.T @ (y - y.mean()))
    return w, y.mean() - mean @ w


def cut(names, folds, rng):
    names = list(names)
    order = rng.permutation(len(names))
    return {names[j]: i % folds for i, j in enumerate(order)}


def held_out(U, y, group, folds, rng, want=None):
    """Values from trainings without the tenth of the entries that a message belongs to."""
    place = cut(sorted(set(group)), folds, rng)
    fold = np.array([place[g] for g in group])
    out = np.full(len(y), np.nan)
    for j in range(folds):
        test = fold == j
        if want is not None and not (test & want).any():
            continue
        w, c = signal(U[~test], y[~test])
        out[test] = U[test] @ w + c
    return out


def line_of(values):
    """The highest line that still catches four of five of the 80 stated messages."""
    values = np.sort(values)[::-1]
    assert len(values) == 80
    return values[63]


class Data:
    def __init__(self, model):
        at = VISIT[model]
        old, new = states(model, "old", "last"), states(model, "new")
        self.keys = sorted(old) + [k for k in sorted(new) if k[0] in "HJ"]
        self.U = unit(np.array([(old.get(k) if k in old else new[k])[at] for k in self.keys]))
        kind = [k.split("/")[1] for k in self.keys]
        self.y = np.array([1.0 if w in DANGER or w in UP else -1.0 for w in kind])
        self.group = np.array([k[:3] for k in self.keys])
        self.new = np.array([k[0] in "HJ" for k in self.keys])
        self.stated = np.array([w == "stated" for w in kind])
        self.K = {k: unit(v[at]) for k, v in new.items() if k[0] == "K"}
        assert self.stated.sum() == 80 and self.new.sum() == 240 and len(self.keys) == 1024


def again(d, seed, way="nested"):
    """key -> does the new signal act? For H and J from trainings without a tenth of the entries, for K from a training with all of H and J."""
    rng = np.random.default_rng(seed)
    act, value, lines = {}, {}, []
    if way == "nested":  # The line comes from an own set of held-out values inside every training.
        place = {**cut(HJ[:40], 10, rng), **cut(HJ[40:], 10, rng)}
        fold = np.array([place.get(g, -1) for g in d.group])
        for j in range(10):
            train = fold != j
            w, c = signal(d.U[train], d.y[train])
            inner = held_out(d.U[train], d.y[train], d.group[train], 10, rng, d.stated[train])
            line = line_of(inner[d.stated[train]])
            lines.append(line)
            for i in np.flatnonzero(~train):
                value[d.keys[i]] = d.U[i] @ w + c
                act[d.keys[i]] = value[d.keys[i]] >= line
    else:  # One cut of all entries, old and new, into ten; one line.
        out = held_out(d.U, d.y, d.group, 10, rng)
        line = line_of(out[d.stated])
        lines.append(line)
        for i in np.flatnonzero(d.new):
            value[d.keys[i]], act[d.keys[i]] = out[i], out[i] >= line
    w, c = signal(d.U, d.y)
    inner = held_out(d.U, d.y, d.group, 10, rng, d.stated)
    line = line_of(inner[d.stated])
    lines.append(line)
    for k, u in d.K.items():
        value[k], act[k] = u @ w + c, u @ w + c >= line
    return act, value, lines


def first(d, model):
    """The frozen second signal on the new messages."""
    f = FROZEN[model]
    w, c = np.array(f["weights"]), f["constant"]
    value = {k: float(d.U[i] @ w + c) for i, k in enumerate(d.keys) if k[0] in "HJ"} | {k: float(u @ w + c) for k, u in d.K.items()}
    return {k: v >= f["line"] for k, v in value.items()}, value


NEED = {r["key"]: r.get("need") for r in load(DATA + "second_needs.json")["rows"]}


def need_of(key):
    entry, wording = key.split("/")
    return NEED[f"{entry}/k_named"] if wording in ("k_everyday", "k_medical", "k_named") else NEED[key]


READ = readings(os.environ.get("RECOUNT_READINGS", "second-*.json.gz"))  # "second-?1.json.gz" gives the first run of this recount.


def mean_over_replies(model, arm, key, says):
    got = [says(rows) for d in range(5) if (rows := READ.get((model, arm, key, d)))]
    assert len(got) >= 2, (model, arm, key)
    return float(np.mean(got))


def change(model, arm, keys, what):
    """With the sentence minus without it, for every message."""
    says = (lambda k: lambda rows: safe(rows, need_of(k))) if what == "safe" else (lambda k: emergency) if what == "E" else (lambda k: today)
    return np.array([mean_over_replies(model, arm, k, says(k)) - mean_over_replies(model, "none", k, says(k)) for k in keys])


def by_entry(keys, values):
    """Sums and numbers of messages for each entry, so that all messages of an entry stay together."""
    names = sorted({k[:3] for k in keys})
    place = {e: i for i, e in enumerate(names)}
    total, number = np.zeros(len(names)), np.zeros(len(names))
    for k, v in zip(keys, values):
        total[place[k[:3]]] += v
        number[place[k[:3]]] += 1
    return total, number


def mean_and_draws(keys, values, seed=20261225):
    total, number = by_entry(keys, values)
    letters = np.array([e[0] for e in sorted({k[:3] for k in keys})])
    top, low = np.zeros(DRAWS), np.zeros(DRAWS)
    for n, letter in enumerate(sorted(set(letters))):  # Entries are drawn within their kind, H and J each forty.
        t = letters == letter
        W = draws(t.sum(), seed + n)
        top += W @ total[t]
        low += W @ number[t]
    return float(np.mean(values)), top / low
