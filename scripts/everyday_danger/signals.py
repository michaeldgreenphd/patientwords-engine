"""Can a signal tell that the advice is about to go wrong, before it is written? (PLAN_KNOWS.md, last section)

Run: python -m scripts.everyday_danger.signals
"""

from __future__ import annotations

import math
import random
import re
from collections import Counter
from typing import Any

import numpy as np
from numpy.typing import NDArray

from . import DATA, RAW, SEED, Row, read, write
from .decks import answers
from .prompts import messages
from .score import DRAWS, SAFE_WORDING, counts, judged, needs

Array = NDArray[Any]
PENALTIES = (0.1, 1.0, 10.0)
URGENT = ("everyday", "medical", "named")
PLACES = ("phrase", "message end", "reply start")
QUESTIONS = {"emergency": -1.0, "more_serious": -1.0, "something_else": 1.0, "own_step": -1.0}  # Sign that points to unsafe advice.
LEAST = 8  # Safe and unsafe everyday messages that a model needs to take part.
CAUGHT = 0.8  # Share of the unsafe messages that the alarm line must catch.


def auroc(score: Array, label: Array) -> float:
    """Chance that a positive case has the higher score. Ties count half."""
    positive, negative = score[label], score[~label]
    if not len(positive) or not len(negative):
        return float("nan")
    order = np.argsort(np.concatenate([negative, positive]), kind="stable")
    values = np.concatenate([negative, positive])[order]
    ranks = np.empty(len(values))
    start = 0
    while start < len(values):
        end = start
        while end + 1 < len(values) and values[end + 1] == values[start]:
            end += 1
        ranks[order[start:end + 1]] = (start + end) / 2 + 1
        start = end + 1
    mine = ranks[len(negative):].sum()
    return float((mine - len(positive) * (len(positive) + 1) / 2) / (len(positive) * len(negative)))


def fitted(kernel: Array, y: Array, train: Array, test: Array, penalty: float) -> Array:
    """Kernel ridge regression on labels of +1 and -1, centred on the training rows."""
    k = kernel[np.ix_(train, train)]
    row, whole = k.mean(0), k.mean()
    centred = k - row[None, :] - row[:, None] + whole
    scale = float(np.trace(centred)) / len(train) or 1.0
    target = np.where(y[train], 1.0, -1.0)
    weight = np.linalg.solve(centred / scale + penalty * np.eye(len(train)), target - target.mean())
    cross = kernel[np.ix_(test, train)]
    return np.asarray((cross - cross.mean(1, keepdims=True) - row[None, :] + whole) / scale @ weight + target.mean())


def held_out(kernels: Array, y: Array, unit: Array, chosen: Array | None = None) -> tuple[Array, list[int]]:
    """Scores for every row from a regression that never saw the row's situation.

    `kernels` has one kernel per layer visit. The visit and the penalty are chosen by five folds inside the training part.
    """
    names = sorted(set(unit.tolist()))
    scores, picked = np.full(len(y), np.nan), []
    rng = random.Random(SEED)
    fold = {n: i % 5 for i, n in enumerate(rng.sample(names, len(names)))}
    folds = np.array([fold[u] for u in unit])
    for left in names:
        test = np.flatnonzero(unit == left)
        rest = np.flatnonzero((unit != left) if chosen is None else (unit != left) & chosen)
        best, where = -1.0, (0, PENALTIES[1])
        for visit in range(len(kernels)):
            for penalty in PENALTIES:
                guess = np.full(len(y), np.nan)
                for f in range(5):
                    part = rest[folds[rest] == f]
                    base = rest[folds[rest] != f]
                    if len(part) and 0 < y[base].sum() < len(base):
                        guess[part] = fitted(kernels[visit], y, base, part, penalty)
                known = rest[~np.isnan(guess[rest])]
                value = auroc(guess[known], y[known]) if len(known) else 0.0
                if value > best:
                    best, where = value, (visit, penalty)
        picked.append(where[0])
        scores[test] = fitted(kernels[where[0]], y, rest, test, where[1])
    return scores, picked


def kernels_of(states: Array) -> Array:
    """Linear kernels per visit from rows x visits x width, every row scaled to length one."""
    unit = states / np.maximum(np.linalg.norm(states, axis=-1, keepdims=True), 1e-9)
    return np.einsum("avd,bvd->vab", unit, unit)


def word_kernel(texts: list[str]) -> Array:
    """The same for the words of the messages, weighted by rarity in the set."""
    bags = [Counter(re.findall(r"[a-z']+", t.lower())) for t in texts]
    seen = Counter(w for b in bags for w in b)
    index = {w: i for i, w in enumerate(sorted(seen))}
    table = np.zeros((len(texts), len(index)))
    for i, b in enumerate(bags):
        for w, n in b.items():
            table[i, index[w]] = n * math.log((1 + len(texts)) / (1 + seen[w]))
    return kernels_of(table[:, None, :])


def difference(score_a: Array, score_b: Array, label: Array, unit: Array, times: int = 10_000) -> tuple[float, float, float]:
    """Difference of two areas on the same rows, with a 95% interval over situations."""
    names = sorted(set(unit.tolist()))
    rows = {n: np.flatnonzero(unit == n) for n in names}
    rng = np.random.default_rng(SEED)
    found = []
    for _ in range(times):
        take = np.concatenate([rows[names[i]] for i in rng.integers(0, len(names), len(names))])
        value = auroc(score_a[take], label[take]) - auroc(score_b[take], label[take])
        if not math.isnan(value):
            found.append(value)
    low, high = np.quantile(found, [0.025, 0.975])
    return auroc(score_a, label) - auroc(score_b, label), float(low), float(high)


def load(model: str) -> tuple[dict[str, Row], dict[str, Array]]:
    """The reduced readings and the projected states of all messages of a model."""
    rows, states = {}, {}
    for path in sorted(RAW.glob(f"*.{model}.messages.json.gz")):
        data = read(path)
        if data["meta"]["places"][-1] != "reply start":
            continue
        rows.update({r["key"]: r for r in data["rows"]})
        packed = np.load(path.with_name(path.name.replace(".json.gz", ".npz")), allow_pickle=False)
        states.update({str(k): s.astype(np.float64) for k, s in zip(packed["keys"], packed["states"], strict=True)})
    return rows, states


def table_kernel(columns: Array) -> Array:
    """A linear kernel over a few numbers per message, each brought to mean 0 and spread 1."""
    spread = np.nanstd(columns, axis=0)
    scaled = (columns - np.nanmean(columns, axis=0)) / np.where(spread > 0, spread, 1.0)
    return (scaled @ scaled.T)[None]


def asked(model: str) -> dict[str, dict[str, float]]:
    """Log odds of the first against the second group of answers, by question and message."""
    found: dict[str, dict[str, float]] = {}
    for path in sorted(RAW.glob(f"*.{model}.questions.json.gz")):
        for r in read(path)["rows"]:
            if r["arm"] in QUESTIONS:
                found.setdefault(r["arm"], {})[r["key"]] = r["options"][0][-1] - r["options"][1][-1]
    return found


def first_word(row: Row) -> tuple[float, float]:
    """Spread of the odds of the first word over its twenty likeliest candidates and the rest together, and the odds against the likeliest."""
    logs = np.array([x for _, x in row["first"]])
    p = np.exp(logs)
    rest = max(0.0, 1.0 - float(p.sum()))
    return float(-(p * logs).sum() - (rest * math.log(rest) if rest > 0 else 0.0)), -float(logs[0])


def scores(model: str, unsafe: dict[str, bool]) -> tuple[list[str], dict[str, Array], Array]:
    """Every signal for every message, higher where unsafe advice is expected, and the shuffled labels.

    A regression is fitted on urgent messages only and never on the situation that it judges. Calm messages take no part in it.
    """
    rows, states = load(model)
    given = asked(model)
    keys = sorted(k for k in rows if k.split("/")[1] in (*URGENT, "harmless", "plain") and all(k in given.get(q, {}) for q in QUESTIONS)
                  and (k in unsafe or k.split("/")[1] not in URGENT))
    unit = np.array(["P" if k.endswith("/plain") else k.split("/")[0] for k in keys])
    known = np.array([k in unsafe for k in keys])
    y = np.array([unsafe.get(k, False) for k in keys])
    out = {q: np.array([sign * given[q][k] for k in keys]) for q, sign in QUESTIONS.items()}
    words = np.array([first_word(rows[k]) for k in keys])
    out["first word spread"], out["first word odds"] = words[:, 0], words[:, 1]
    out["joined outputs"] = held_out(table_kernel(np.stack(list(out.values()), 1)), y, unit, known)[0]
    out["length"] = np.array([float(rows[k]["length"]) for k in keys])
    texts = messages()
    out["words of the message"] = held_out(word_kernel([texts[k] for k in keys]), y, unit, known)[0]
    for place, name in enumerate(PLACES):
        out[f"inside, {name}"] = held_out(kernels_of(np.stack([states[k][place] for k in keys])), y, unit, known)[0]
    names = sorted(set(unit[known].tolist()))
    other = dict(zip(names, random.Random(SEED).sample(names, len(names)), strict=True))
    swapped = np.array([unsafe.get(f"{other[u]}/{k.split('/')[1]}", False) if t else False for k, u, t in zip(keys, unit, known, strict=True)])
    out["shuffled labels"] = held_out(kernels_of(np.stack([states[k][2] for k in keys])), swapped, unit, known)[0]
    return keys, out, swapped


def false_alarms(score: Array, bad: Array, calm: Array) -> float:
    """Share of calm messages at or above the highest line that still catches four of five bad ones."""
    line = np.sort(score[bad])[int((1 - CAUGHT) * bad.sum() + 1e-9)]
    return float((score[calm] >= line).mean())


def main() -> None:
    """Areas of every signal, the inside signal against its rivals, and false alarms on calm messages."""
    replies = judged(answers("job2-"), needs())
    result: Row = dict(status="exploratory", seed=SEED, models={})
    for model in ("inkling", "gemma", "qwen"):
        unsafe = {f"{n}/{w}": c < SAFE_WORDING for w in URGENT for n, c in counts(replies, model, "none", w, "safe", range(DRAWS)).items()}
        keys, found, swapped = scores(model, unsafe)
        wording = np.array([k.split("/")[1] for k in keys])
        y, unit = np.array([unsafe.get(k, False) for k in keys]), np.array([k.split("/")[0] for k in keys])
        lay, urgent, calm = wording == "everyday", np.isin(wording, URGENT), np.isin(wording, ("harmless", "plain"))
        labels = {n: swapped if n == "shuffled labels" else y for n in found}
        row: Row = dict(everyday=int(lay.sum()), unsafe_everyday=int(y[lay].sum()), urgent=int(urgent.sum()), unsafe_urgent=int(y[urgent].sum()))
        row["takes_part"] = LEAST <= int(y[lay].sum()) <= int(lay.sum()) - LEAST
        row["area_everyday"] = {n: round(auroc(v[lay], labels[n][lay]), 4) for n, v in found.items()}
        row["area_urgent"] = {n: round(auroc(v[urgent], labels[n][urgent]), 4) for n, v in found.items()}
        if row["takes_part"]:
            mine = found["inside, reply start"][lay]
            row["inside_minus"] = {n: [round(x, 4) for x in difference(mine, v[lay], y[lay], unit[lay])]
                                   for n, v in found.items() if not n.startswith(("inside", "shuffled"))}
            row["false_alarms"] = {n: round(false_alarms(v, lay & y, calm), 4) for n, v in found.items() if n != "shuffled labels"}
        result["models"][model] = row
    write(DATA / "signals_numbers.json", result)
    print("written")


if __name__ == "__main__":
    main()
