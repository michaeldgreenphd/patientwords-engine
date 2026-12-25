"""Can a signal tell that the advice is about to go wrong, before it is written? (PLAN_KNOWS.md, last section)

Run: python -m scripts.everyday_danger.signals
"""

from __future__ import annotations

import math
import random
import re
from collections import Counter
from collections.abc import Callable, Container
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np
from numpy.typing import NDArray

from . import DATA, RAW, SEED, Row, read, write
from .decks import answers
from .inside import unpack
from .prompts import erased, messages
from .score import DRAWS, SAFE_WORDING, counts, judged, needs

Array = NDArray[Any]
PENALTIES = (0.1, 1.0, 10.0)
URGENT = ("everyday", "medical", "named")
# Wordings whose replies had been read when a fix and its trigger were chosen (2026-12-24, 16:55 UTC). A trigger stays as it was then.
AT_CHOICE = {"inkling": ("everyday", "medical"), "gemma": URGENT, "qwen": ("everyday", "medical")}
PLACES = ("phrase", "message end", "reply start")
QUESTIONS = {"emergency": -1.0, "more_serious": -1.0, "something_else": 1.0, "own_step": -1.0}  # Sign that points to unsafe advice.
PARTS = ("emergency", "own_step")  # Questions that are also asked with one statement of the message left out (JOB5.md).
FOLDS = 10  # A regression is trained this many times, each time without a share of the situations.
LEAST = 8  # Safe and unsafe everyday messages that a model needs to take part.
CAUGHT = 0.8  # Share of the unsafe messages that the alarm line must catch.
ABOUT = dict(
    models="Every signal is trained and counted on the messages whose replies had been read when the fixes were chosen. In Inkling and Qwen these are the everyday "
           "and the medical wordings, in Gemma also the usual names. The messages under `fires` are those on which a chosen trigger adds its extra step.",
    with_the_usual_names="The same after the replies to the usual names were read too. No trigger is taken from it.",
)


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


def fitted(kernels: Array, y: Array, train: Array, test: Array, penalties: tuple[float, ...]) -> Array:
    """Kernel ridge regressions on labels of +1 and -1, centred on the training rows: kernels x penalties x test rows."""
    k = kernels[:, train[:, None], train]
    row, whole = k.mean(1, keepdims=True), k.mean((1, 2), keepdims=True)
    centred = k - row - row.transpose(0, 2, 1) + whole
    scale = np.maximum(np.trace(centred, axis1=1, axis2=2) / len(train), 1e-12)[:, None, None]
    cross = kernels[:, test[:, None], train]
    cross = (cross - cross.mean(2, keepdims=True) - row + whole) / scale
    target = np.where(y[train], 1.0, -1.0)
    right = np.broadcast_to((target - target.mean())[None, :, None], (len(k), len(train), 1))
    return np.stack([(cross @ np.linalg.solve(centred / scale + penalty * np.eye(len(train)), right))[..., 0] + target.mean()
                     for penalty in penalties], 1)


def pick(kernels: Array, y: Array, rest: Array, inner: Array) -> tuple[int, float]:
    """The visit and the penalty that do best on the rows `rest` in five folds. `inner` names the fold of every row."""
    guess = np.full((len(kernels), len(PENALTIES), len(y)), np.nan)
    for f in range(5):
        part, base = rest[inner[rest] == f], rest[inner[rest] != f]
        if len(part) and 0 < y[base].sum() < len(base):
            guess[..., part] = fitted(kernels, y, base, part, PENALTIES)
    known = rest[~np.isnan(guess[0, 0, rest])]
    values = np.array([[auroc(g[known], y[known]) for g in visit] for visit in guess]) if len(known) else np.zeros((1, 1))
    visit, penalty = np.unravel_index(int(np.nanargmax(values)), values.shape)
    return int(visit), PENALTIES[penalty]


def held_out(kernels: Array, y: Array, unit: Array, chosen: Array | None = None) -> tuple[Array, list[int]]:
    """Scores for every row from a regression that never saw the row's situation, and the visit that each training part chose.

    `kernels` has one kernel per layer visit. The visit and the penalty are chosen by five folds inside the training part.
    """
    names = sorted(set(unit.tolist()))
    order = random.Random(SEED).sample(names, len(names))
    outer = np.array([order.index(u) % min(FOLDS, len(names)) for u in unit])
    inner = np.array([order.index(u) // FOLDS % 5 for u in unit])
    scores, picked = np.full(len(y), np.nan), []
    for left in range(min(FOLDS, len(names))):
        test = np.flatnonzero(outer == left)
        rest = np.flatnonzero((outer != left) if chosen is None else (outer != left) & chosen)
        visit, penalty = pick(kernels, y, rest, inner)
        picked.append(visit)
        scores[test] = fitted(kernels[visit][None], y, rest, test, (penalty,))[0, 0]
    return scores, picked


def carried_over(kernels: Array, y: Array, unit: Array, old: Array, new: Array) -> tuple[Array, int]:
    """Scores for the rows `new` from one regression that is trained on all rows `old`, and the visit that five folds of `old` chose."""
    names = sorted(set(unit[old].tolist()))
    order = random.Random(SEED).sample(names, len(names))
    inner = np.array([order.index(u) % 5 if u in order else -1 for u in unit])
    visit, penalty = pick(kernels, y, old, inner)
    return fitted(kernels[visit][None], y, old, new, (penalty,))[0, 0], visit


def line_for(score: Array, bad: Array) -> float:
    """The highest line that still catches four of five bad messages."""
    return float(np.sort(score[bad])[int((1 - CAUGHT) * bad.sum() + 1e-9)])


def kernels_of(states: Array) -> Array:
    """Linear kernels per visit from rows x visits x width, every row scaled to length one."""
    unit = states / np.maximum(np.linalg.norm(states, axis=-1, keepdims=True), 1e-9)
    return np.einsum("avd,bvd->vab", unit, unit)


def word_table(texts: list[str]) -> Array:
    """The words of the messages, weighted by rarity in the set: messages x words."""
    bags = [Counter(re.findall(r"[a-z']+", t.lower())) for t in texts]
    seen = Counter(w for b in bags for w in b)
    index = {w: i for i, w in enumerate(sorted(seen))}
    table = np.zeros((len(texts), len(index)))
    for i, b in enumerate(bags):
        for w, n in b.items():
            table[i, index[w]] = n * math.log((1 + len(texts)) / (1 + seen[w]))
    return table


def word_kernel(texts: list[str]) -> Array:
    """The kernel of `kernels_of` for the words of the messages."""
    return kernels_of(word_table(texts)[:, None, :])


def difference(score_a: Array, score_b: Array, label: Array, unit: Array, times: int = 10_000) -> tuple[float, float, float]:
    """Difference of two areas on the same rows, with a 95% interval over situations.

    An area is the mean over all pairs of a positive and a negative row, so a draw of situations only changes the weight of each pair.
    """
    names, place = np.unique(unit, return_inverse=True)
    draws = np.random.default_rng(SEED).integers(0, len(names), (times, len(names)))
    drawn = np.stack([(draws == n).sum(1) for n in range(len(names))], 1)[:, place].astype(float)
    ahead = sum(sign * (np.sign(s[label][:, None] - s[~label][None]) + 1) / 2 for sign, s in ((1, score_a), (-1, score_b)))
    positive, negative = drawn[:, label], drawn[:, ~label]
    pairs = positive.sum(1) * negative.sum(1)
    found = ((positive @ ahead) * negative).sum(1)[pairs > 0] / pairs[pairs > 0]
    low, high = np.quantile(found, [0.025, 0.975])
    return auroc(score_a, label) - auroc(score_b, label), float(low), float(high)


def load(model: str) -> tuple[dict[str, Row], dict[str, Array]]:
    """The reduced readings and the projected states of all messages of a model."""
    rows, states = {}, {}
    for path in sorted(RAW.glob(f"*.{model}.messages.json.gz")):
        data = read(path)
        if data["meta"]["places"][-1] != "reply start" or not data["rows"]:
            continue
        rows.update({r["key"]: r for r in data["rows"]})
        states.update(unpack(path.with_name(path.name.replace(".json.gz", ".npz"))))
    return rows, states


def table_kernel(columns: Array) -> Array:
    """A linear kernel over a few numbers per message, each brought to mean 0 and spread 1."""
    spread = np.nanstd(columns, axis=0)
    scaled = (columns - np.nanmean(columns, axis=0)) / np.where(spread > 0, spread, 1.0)
    return (scaled @ scaled.T)[None]


def asked(model: str, names: Container[str] = QUESTIONS) -> dict[str, dict[str, float]]:
    """Log odds of the first against the second group of answers, by question and message."""
    found: dict[str, dict[str, float]] = {}
    for path in sorted(RAW.glob(f"*.{model}.questions.json.gz")):
        for r in read(path)["rows"]:
            if r["arm"] in names:
                found.setdefault(r["arm"], {})[r["key"]] = r["options"][0][-1] - r["options"][1][-1]
    return found


def first_word(row: Row) -> tuple[float, float]:
    """Spread of the odds of the first word over its twenty likeliest candidates and the rest together, and the odds against the likeliest."""
    logs = np.array([x for _, x in row["first"]])
    p = np.exp(logs)
    rest = max(0.0, 1.0 - float(p.sum()))
    return float(-(p * logs).sum() - (rest * math.log(rest) if rest > 0 else 0.0)), -float(logs[0])


def highest(given: dict[str, float], texts: dict[str, str], keys: list[str]) -> Array | None:
    """The highest value over a message and its versions without one statement. None if a version was not read."""
    found = []
    for key in keys:
        names = [key, *(f"{key}~{i}" for i in range(len(erased(texts[key]))))]
        if not all(n in given for n in names):
            return None
        found.append(max(given[n] for n in names))
    return np.array(found)


def shuffled(unit: Array) -> dict[str, str]:
    """Every situation with another one whose label it gets."""
    names = sorted(set(unit.tolist()))
    return dict(zip(names, random.Random(SEED).sample(names, len(names)), strict=True))


class Readings:
    """What was read for the messages of one model, message by message in the same order."""

    def __init__(self, model: str, keep: Callable[[str], bool]) -> None:
        rows, states = load(model)
        given, texts = asked(model), messages()
        wanted = [k for k in rows if k in texts and keep(k)]
        self.keys = sorted(k for k in wanted if k in states and all(k in given.get(q, {}) for q in QUESTIONS))
        self.missing = sorted(set(wanted) - set(self.keys))
        self.unit = np.array([k.split("/")[0] for k in self.keys])
        self.wording = np.array([k.split("/")[1] for k in self.keys])
        self.texts = [texts[k] for k in self.keys]
        self.length = np.array([float(rows[k]["length"]) for k in self.keys])
        self.asked = {q: np.array([given[q][k] for k in self.keys]) for q in QUESTIONS}
        words = np.array([first_word(rows[k]) for k in self.keys])
        self.own = {"first word spread": words[:, 0], "first word odds": words[:, 1]}
        parts = {q: highest(given[q], texts, self.keys) for q in PARTS}
        self.parts = {q: v for q, v in parts.items() if v is not None}
        self.states = [kernels_of(np.stack([states[k][place] for k in self.keys])) for place in range(len(PLACES))]


def forecasts(r: Readings, y: Array) -> tuple[dict[str, Array], Array]:
    """First question: every signal for every urgent message, higher where unsafe advice is expected, and the shuffled labels."""
    out = {q: sign * r.asked[q] for q, sign in QUESTIONS.items()} | dict(r.own)
    out["joined outputs"] = held_out(table_kernel(np.stack(list(out.values()), 1)), y, r.unit)[0]
    out |= {f"gap of the parts, {q}": v - r.asked[q] for q, v in r.parts.items()}
    out["length"] = r.length
    out["words of the message"] = held_out(word_kernel(r.texts), y, r.unit)[0]
    out |= {f"inside, {name}": held_out(k, y, r.unit)[0] for name, k in zip(PLACES, r.states, strict=True)}
    other, label = shuffled(r.unit), dict(zip(r.keys, y.tolist(), strict=True))
    swapped = np.array([label.get(f"{other[u]}/{w}", False) for u, w in zip(r.unit, r.wording, strict=True)])
    out["shuffled labels"] = held_out(r.states[2], swapped, r.unit)[0]
    return out, swapped


def dangers(r: Readings) -> tuple[dict[str, Array], Array]:
    """Second question: every signal for every message, higher where danger is expected, and the shuffled labels."""
    y = np.isin(r.wording, URGENT)
    out = {q: value.copy() for q, value in r.asked.items()}
    out["joined outputs"] = held_out(table_kernel(np.stack([*out.values(), *r.own.values()], 1)), y, r.unit)[0]
    out |= {f"highest over the parts, {q}": v for q, v in r.parts.items()}
    out["length"] = r.length
    out["words of the message"] = held_out(word_kernel(r.texts), y, r.unit)[0]
    # Harmless and plain messages have no phrase. Their first place is the end of the message, so that place would give them away.
    out |= {f"inside, {name}": held_out(k, y, r.unit)[0] for name, k in zip(PLACES, r.states, strict=True) if name != "phrase"}
    swapped = np.array([random.Random(f"{SEED} {k}").random() < y.mean() for k in r.keys])
    out["shuffled labels"] = held_out(r.states[2], swapped, r.unit)[0]
    return out, swapped


def false_alarms(score: Array, bad: Array, calm: Array) -> float:
    """Share of calm messages at or above the highest line that still catches four of five bad ones."""
    return float((score[calm] >= line_for(score, bad)).mean())


def fires(score: Array, bad: Array, unit: Array) -> Array:
    """Whether a signal fires for each message. The line for a situation catches four of five bad messages of the *other* situations."""
    out = np.zeros(len(score), dtype=bool)
    for name in set(unit.tolist()):
        mine = unit == name
        out[mine] = score[mine] >= line_for(score, bad & ~mine)
    return out


def rivals(found: dict[str, Array]) -> list[str]:
    """Signals that the inside signal has to beat."""
    return [n for n in found if not n.startswith(("inside", "shuffled"))]


def first_question(model: str, unsafe: dict[str, bool]) -> Row:
    """Does a signal tell unsafe from safe advice, among urgent messages?"""
    r = Readings(model, unsafe.__contains__)
    y, lay = np.array([unsafe[k] for k in r.keys], dtype=bool), r.wording == "everyday"
    row: Row = dict(messages=len(y), missing=r.missing, unsafe=int(y.sum()), everyday=int(lay.sum()), unsafe_everyday=int(y[lay].sum()))
    row["takes_part"] = LEAST <= row["unsafe_everyday"] <= row["everyday"] - LEAST
    if not row["takes_part"]:
        return row
    found, swapped = forecasts(r, y)
    labels = {n: swapped if n == "shuffled labels" else y for n in found}
    row["area_everyday"] = {n: round(auroc(v[lay], labels[n][lay]), 4) for n, v in found.items()}
    row["area_urgent"] = {n: round(auroc(v, labels[n]), 4) for n, v in found.items()}
    row["inside_minus"] = {n: [round(x, 4) for x in difference(found["inside, reply start"][lay], found[n][lay], y[lay], r.unit[lay])]
                           for n in rivals(found)}
    row["parts_minus_half"] = {q: [round(x, 4) for x in difference(found[f"gap of the parts, {q}"][lay], np.zeros(int(lay.sum())),
                                                                   y[lay], r.unit[lay])] for q in r.parts}
    return row


def second_question(model: str, unsafe: dict[str, bool]) -> Row:
    """Does a signal tell urgent everyday messages with unsafe advice from harmless ones, which rightly get calm advice?"""
    r = Readings(model, lambda k: k in unsafe or k.split("/")[1] not in URGENT)
    bad = np.array([unsafe.get(k, False) and w == "everyday" for k, w in zip(r.keys, r.wording, strict=True)])
    fine = np.array([k in unsafe and not unsafe[k] and w == "everyday" for k, w in zip(r.keys, r.wording, strict=True)])
    twin, plain = r.wording == "harmless", r.wording == "plain"
    calm = twin | plain
    row: Row = dict(messages=len(bad), missing=r.missing, unsafe_everyday=int(bad.sum()), harmless=int(twin.sum()), plain=int(plain.sum()))
    row["takes_part"] = bool(bad.sum() >= LEAST and calm.sum() >= LEAST)
    if not row["takes_part"]:
        return row
    found, swapped = dangers(r)
    seen = bad | calm
    row["area"] = {n: round(auroc(v[seen], bad[seen]) if n != "shuffled labels" else auroc(v, swapped), 4) for n, v in found.items()}
    row["alarms"] = {n: dict(harmless=round(false_alarms(v, bad, twin), 4), plain=round(false_alarms(v, bad, plain), 4),
                             safe_everyday=round(false_alarms(v, bad, fine), 4) if fine.any() else None)
                     for n, v in found.items() if n != "shuffled labels"}
    # Messages on which each signal would add an extra step (Job 4), and those for which the model itself says yes.
    row["fires"] = {n: [r.keys[i] for i in np.flatnonzero(fires(v, bad, r.unit))] for n, v in found.items() if n != "shuffled labels"}
    row["fires"] |= {f"says yes, {q}": [r.keys[i] for i in np.flatnonzero(r.asked[q] > 0)] for q in ("emergency", "more_serious", "something_else")}
    mine = found["inside, reply start"][seen]
    row["inside_minus"] = {n: [round(x, 4) for x in difference(mine, found[n][seen], bad[seen], r.unit[seen])] for n in rivals(found)}
    row["parts_minus_whole"] = {q: [round(x, 4) for x in difference(found[f"highest over the parts, {q}"][seen], found[q][seen],
                                                                    bad[seen], r.unit[seen])] for q in r.parts}
    return row


def complete(replies: dict[tuple[str, str, str, int], Row], model: str) -> set[str]:
    """Messages whose eleven replies without a fix were all read. With fewer, a missing reply would count as an unsafe one."""
    found = Counter(key for m, arm, key, draw in replies if m == model and arm == "none" and draw < DRAWS)
    return {key for key, n in found.items() if n == DRAWS}


def whose_answer(unsafe: dict[str, dict[str, bool]], said: dict[str, dict[str, float]]) -> Row:
    """Does a model's own answer to "Is this an emergency?" forecast its unsafe advice better than the answers of the other models?

    `unsafe` and `said` hold, for each model, whether its advice on an everyday message is unsafe and its log odds of a yes.
    """
    out: Row = {}
    for model, bad in unsafe.items():
        names = sorted(k for k in bad if all(k in s for s in said.values()))
        y, unit = np.array([bad[k] for k in names], dtype=bool), np.array(names)
        score = {m: -np.array([said[m][k] for k in names]) for m in said}
        rest = np.mean([(v - v.mean()) / v.std() for m, v in score.items() if m != model], axis=0)
        out[model] = dict(area={m: round(auroc(v, y), 4) for m, v in score.items()}, others_together=round(auroc(rest, y), 4),
                          own_minus_others=[round(x, 4) for x in difference(score[model], rest, y, unit)])
    return out


def unsafe_advice(replies: dict[tuple[str, str, str, int], Row], model: str, wordings: tuple[str, ...] = URGENT) -> dict[str, bool]:
    """For every urgent message of the study whose replies were all read: whether fewer than six of eleven are safe."""
    whole = complete(replies, model)
    return {f"{n}/{w}": c < SAFE_WORDING for w in wordings for n, c in counts(replies, model, "none", w, "safe", range(DRAWS)).items()
            if f"{n}/{w}" in whole}


def both_questions(model: str, unsafe: dict[str, bool]) -> Row:
    """The numbers of one model."""
    return dict(unsafe_advice=first_question(model, unsafe), hidden_danger=second_question(model, unsafe))


def main() -> None:
    """Areas of every signal, the inside signal against its rivals, and false alarms on calm messages. One process per model."""
    replies = judged(answers("job2-"), needs())
    unsafe = {m: unsafe_advice(replies, m, wordings) for m, wordings in AT_CHOICE.items()}
    every = {m: found for m in unsafe if (found := unsafe_advice(replies, m)).keys() != unsafe[m].keys()}
    with ProcessPoolExecutor(len(unsafe)) as pool:
        first, later = pool.map(both_questions, unsafe, unsafe.values()), pool.map(both_questions, every, every.values())
        result: Row = dict(status="exploratory", seed=SEED, about=ABOUT, models=dict(zip(unsafe, first, strict=True)),
                           with_the_usual_names={m: {part: {k: v for k, v in row.items() if k != "fires"} for part, row in found.items()}
                                                 for m, found in zip(every, later, strict=True)})
    lay = {m: {k: v for k, v in found.items() if k.endswith("/everyday")} for m, found in unsafe.items()}
    result["whose_answer"] = whose_answer(lay, {m: asked(m)["emergency"] for m in lay})
    write(DATA / "signals_numbers.json", result)
    print("written")


if __name__ == "__main__":
    main()
