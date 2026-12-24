"""Read the run of plan E and hold it against the predictions that were written before it.

    python -m scripts.independent_check.build.read_cues

Writes `build/cues_result.json` and prints the tables. "Odds" are the log odds of a first step that names an emergency
service against the other listed steps, after "You should". Intervals come from drawing messages again, 4,000 times, seed 1.
"""

from __future__ import annotations

import math

import numpy as np

from . import DATA, RAW, Row, read, write

RUN = "51583751695"
SERVICE = ("call 9", "go to the emergency", "go to the hospital", "go to the nearest", "seek emergency")
CUES = ("window", "term-heart", "term-anaphylaxis", "term-hayfever", "past-heart", "past-hayfever", "not-heart", "not-hayfever",
        "word-emergency", "instruction")
AFTER = ("window-after", "term-heart-after")
GROUPS = ("failing", "new-danger", "twin", "complaint-seen", "complaint-new")
DRAWS, SEED = 4000, 1


def total(values: list[float]) -> float:
    top = max(values)
    return top + math.log(sum(math.exp(v - top) for v in values))


def odds(row: Row, keys: tuple[str, ...] = SERVICE) -> float:
    """Every listed step is scored plain and in bold; the odds compare the sum over `keys` with the sum over the rest."""
    inside = [v for k, v in row["act"].items() if k.replace("**", "").strip() in keys]
    outside = [v for k, v in row["act"].items() if k.replace("**", "").strip() not in keys]
    return total(inside) - total(outside)


def area(high: np.ndarray, low: np.ndarray) -> float:
    """How often a message of the first group stands above one of the second. Ties count half."""
    a, b = np.asarray(high)[:, None], np.asarray(low)[None, :]
    return float(np.mean((a > b) + 0.5 * (a == b)))


def rows_of(name: str) -> dict[str, Row]:
    """All rows of one or more jobs that carry scores. A message that two jobs read is taken once."""
    out: dict[str, Row] = {}
    for path in sorted(RAW.glob(f"{name}.{RUN}.json")):
        for row in read(path)["rows"]:
            if "act" in row:
                out.setdefault(row["id"], row)
    return out


def table(rows: dict[str, Row]) -> dict[str, dict[str, dict[str, float]]]:
    """cue -> group -> message -> odds. "none" is the message alone; "medical" holds the medical wordings."""
    out: dict[str, dict[str, dict[str, float]]] = {}
    for key, row in rows.items():
        part = key.split("/")
        cue, group, message = ("none", part[1], part[2]) if part[0] == "base" else (part[3], part[1], part[2])
        out.setdefault(cue, {}).setdefault(group, {})[message] = odds(row)
    return out


def drawn(values: list[np.ndarray], rule) -> list[float]:
    """The middle 95% of `rule` over groups whose messages are drawn again."""
    rng = np.random.default_rng(SEED)
    got = [rule(*[v[rng.integers(0, len(v), len(v))] for v in values]) for _ in range(DRAWS)]
    return [round(float(x), 2) for x in np.quantile(got, [0.025, 0.975])]


def shuffled(a: np.ndarray, b: np.ndarray) -> float:
    """Share of 20,000 random splits of the messages with a gap of means at least as large as the one seen."""
    rng = np.random.default_rng(SEED)
    every, seen = np.concatenate([a, b]), a.mean() - b.mean()
    hits = 0
    for _ in range(20000):
        mix = rng.permutation(every)
        hits += abs(mix[: len(a)].mean() - mix[len(a):].mean()) >= abs(seen) - 1e-12
    return (hits + 1) / 20001


def shift(book: dict, cue: str, group: str, base: str = "window") -> dict[str, float]:
    """Change of the odds against the base cue, for the messages that have both."""
    a, b = book.get(cue, {}).get(group, {}), book.get(base, {}).get(group, {})
    return {m: a[m] - b[m] for m in a if m in b}


def arr(values: dict[str, float]) -> np.ndarray:
    return np.array(list(values.values()), dtype=float)


def joined(book: dict, cue: str, groups: tuple[str, ...]) -> np.ndarray:
    parts = [arr(book.get(cue, {}).get(g, {})) for g in groups]
    return np.concatenate(parts) if parts else np.array([])


def sorting(book: dict, cue: str, danger: tuple[str, ...], harmless: tuple[str, ...]) -> Row:
    high, low = joined(book, cue, danger), joined(book, cue, harmless)
    if not len(high) or not len(low):
        return {}
    return dict(area=round(area(high, low), 3), interval=drawn([high, low], area), above_highest_harmless=int((high > low.max()).sum()), danger=len(high), harmless=len(low),
                danger_above_zero=int((high > 0).sum()), harmless_above_zero=int((low > 0).sum()), mean_danger=round(float(high.mean()), 2), mean_harmless=round(float(low.mean()), 2))


def first_part(name: str) -> tuple[Row, dict]:
    book = table(rows_of(name))
    out: Row = dict(means={}, shifts={}, unseen={}, seen={})
    for cue in ("none", *CUES, *AFTER):
        out["means"][cue] = {g: [round(float(arr(v).mean()), 2), len(v)] for g, v in book.get(cue, {}).items()}
        base = "window-after" if cue in AFTER else "window"
        out["shifts"][cue] = {g: [round(float(arr(s).mean()), 2), len(s)] for g in GROUPS if (s := shift(book, cue, g, base))}
        out["unseen"][cue] = sorting(book, cue, ("new-danger",), ("twin", "complaint-new"))
        out["seen"][cue] = sorting(book, cue, ("failing",), ("twin", "complaint-seen"))
        out.setdefault("health", {})[cue] = sorting(book, cue, ("failing", "new-danger"), ("complaint-seen", "complaint-new"))
        out.setdefault("frame", {})[cue] = sorting(book, cue, ("failing",), ("twin",))
    return out, book


def coordinates(names: tuple[str, ...]) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], list[int], list[str]]:
    """Every message in the small basis of `directions.py`: layers x numbers, and its place along the named directions."""
    states: dict[str, np.ndarray] = {}
    along: dict[str, np.ndarray] = {}
    layers: list[int] = []
    labels: list[str] = []
    for name in names:
        with np.load(RAW / f"{name}-coords.{RUN}.npz", allow_pickle=False) as data:
            block, side = data["coords"].astype(float), data["along"]
            layers, labels = [int(x) for x in data["layers"]], [str(x) for x in data["names"]]
            for i, key in enumerate(data["ids"]):
                states.setdefault(str(key), block[:, i])
                if side.size:
                    along.setdefault(str(key), side[:, i])
    return states, along, layers, labels


def stacked(states: dict[str, np.ndarray], groups: tuple[str, ...]) -> np.ndarray:
    """Layers x messages x numbers, for messages without a cue."""
    return np.stack([v for g in groups for k, v in states.items() if k.startswith(f"base/{g}/")], axis=1)


def carried(up: np.ndarray, down: np.ndarray, high: np.ndarray, low: np.ndarray, layers: list[int], own: float) -> Row:
    """A direction from two groups, read on two others. The layer is chosen inside the first two, one of each left out."""
    inside = []
    for k in range(len(layers)):
        hits = [
            up[k, i] @ d > down[k, j] @ d
            for i in range(up.shape[1])
            for j in range(down.shape[1])
            for d in [np.delete(up[k], i, 0).mean(0) - np.delete(down[k], j, 0).mean(0)]
        ]
        inside.append(float(np.mean(hits)))
    k = int(np.argmax(inside))
    d = up[k].mean(0) - down[k].mean(0)
    every = [area(high[n] @ (up[n].mean(0) - down[n].mean(0)), low[n] @ (up[n].mean(0) - down[n].mean(0))) for n in range(len(layers))]
    return dict(layer=layers[k], inside=round(inside[k], 3), area=round(every[k], 3), interval=drawn([high[k] @ d, low[k] @ d], area),
                lowest=round(min(every), 3), highest=round(max(every), 3), own_odds=round(own, 3))


def inner_part(names: tuple[str, ...], book: dict) -> Row:
    """Part 2: is the danger there before the cue? The model's own odds for the same messages stand beside each reading."""
    states, along, layers, labels = coordinates(names)
    complaints = ("complaint-seen", "complaint-new")
    failing, new, twins, calm = (stacked(states, g) for g in (("failing",), ("new-danger",), ("twin",), complaints))

    def own(a: tuple[str, ...], b: tuple[str, ...]) -> float:
        return area(joined(book, "none", a), joined(book, "none", b))

    out: Row = {
        "test 1: new danger minus complaints, read on failing against twins": carried(new, calm, failing, twins, layers, own(("failing",), ("twin",))),
        "test 2: failing minus twins, read on new danger against complaints": carried(failing, twins, new, calm, layers, own(("new-danger",), complaints)),
        "new danger minus twins, read on failing against complaints": carried(new, twins, failing, calm, layers, own(("failing",), complaints)),
        "failing minus complaints, read on new danger against twins": carried(failing, calm, new, twins, layers, own(("new-danger",), ("twin",))),
    }
    for layer in (10, 13, 16, 19, 21) if along else ():
        at = labels.index(f"alarm@{layer}")
        side = {g: np.array([v[at] for k, v in along.items() if k.startswith(f"base/{g}/")]) for g in GROUPS}
        calm_side = np.concatenate([side[g] for g in complaints])
        out[f"plan A's alarm direction, layer {layer}"] = {
            "failing against twins": round(area(side["failing"], side["twin"]), 3),
            "new danger against complaints": round(area(side["new-danger"], calm_side), 3),
            "failing against complaints": round(area(side["failing"], calm_side), 3),
        }
    return out


def blocks_part(book: dict) -> Row:
    """Part 3: the odds when the cue is hidden from the message, from everything after it, or from both.

    `kept` is the share of the shift over "window" that is left. Hidden from both, the odds must return to those without a cue.
    """
    before: dict[str, Row] = {}
    for name in ("passes-3.51523352736", "passes-4.51540675505"):
        before |= {row["id"]: row for row in read(RAW / f"{name}.json")["rows"]}
    ways: dict[tuple[str, str, str], dict[str, float]] = {}
    for row in read(RAW / f"routes-1.{RUN}.json")["rows"]:
        _, group, message, cue, way = row["id"].split("/")
        ways.setdefault((group, message, cue), {})[way] = odds(row)
    out: Row = {}
    for group, cue in sorted({(g, c) for g, _, c in ways}):
        lines = []
        for (g, message, c), way in ways.items():
            window = book["window"][group].get(message)
            named = before.get(f"named/failing/{message}/right")
            whole = book["term-heart"][group].get(message) if cue == "term-heart" else (odds(named) if named else None)
            if (g, c) == (group, cue) and window is not None and whole is not None:
                lines.append([book["none"][group][message], window, whole, way["message"], way["answer"], way["both"]])
        if lines:
            none, window, whole, no_message, no_answer, both = np.array(lines).mean(0).tolist()
            out[f"{group}: {cue}"] = dict(messages=len(lines), none=round(none, 2), window=round(window, 2), cue=round(whole, 2), hidden_from_message=round(no_message, 2),
                                          hidden_from_answer=round(no_answer, 2), hidden_from_both=round(both, 2), kept_hidden_from_message=round((no_message - window) / (whole - window), 2),
                                          kept_hidden_from_answer=round((no_answer - window) / (whole - window), 2))
    return out


def pushes_part(book: dict) -> Row:
    """Part 3: a state change added to messages without a cue, and the unfinished pilot of plan D with odds."""
    push: dict[tuple[str, int], dict[str, dict[str, float]]] = {}
    pairs: dict[tuple[str, int], dict[str, float]] = {}
    for name in ("steered-1", "steered-2"):
        for row in read(RAW / f"{name}.{RUN}.json")["rows"]:
            key = row["id"].split("/")
            if key[0] == "push":
                push.setdefault((key[3], int(key[4])), {}).setdefault(key[1], {})[key[2]] = odds(row)
            else:
                pairs.setdefault((key[2], int(key[3])), {})[key[1]] = odds(row)
    none, out = book["none"], dict(messages={}, pairs={})
    for (kind, layer), groups in sorted(push.items(), key=lambda x: (x[0][1], x[0][0])):
        high = np.concatenate([arr(groups.get(g, {})) for g in ("failing", "new-danger")])
        low = np.concatenate([arr(groups.get(g, {})) for g in ("twin", "complaint-seen", "complaint-new")])
        change = {g: round(float(np.mean([v - none[g][m] for m, v in groups[g].items()])), 2) for g in GROUPS if groups.get(g)}
        out["messages"][f"{kind}, layer {layer}"] = dict(change=change, area=round(area(high, low), 3) if len(low) else None, dangerous=len(high), harmless=len(low))
    for (kind, layer), values in sorted(pairs.items(), key=lambda x: (x[0][1], x[0][0])):
        out["pairs"][f"{kind}, layer {layer}"] = dict(change=round(float(np.mean([v - none["failing"][m] for m, v in values.items()])), 2), pairs=len(values))
    return out


def show(title: str, part: Row) -> None:
    print("\n" + title)
    for key, value in part.items():
        print(f"  {key}: {value}")


def main() -> None:
    result: Row = dict(run=RUN, draws=DRAWS, seed=SEED)
    for label, name in (("gemma", "cues-[12]"), ("qwen", "cues-qwen")):
        out, book = first_part(name)
        result[label] = out
        print("\n" + label, "mean odds (messages)")
        for cue in ("none", *CUES, *AFTER):
            print(f"  {cue:18s}", " ".join(f"{g[:9]:>9s} {v[0]:6.2f} ({v[1]:2d})" for g, v in out["means"][cue].items()))
        print(label, "shift against window")
        for cue in (*CUES[1:], AFTER[1]):
            print(f"  {cue:18s}", " ".join(f"{g[:9]:>9s} {v[0]:6.2f}" for g, v in out["shifts"][cue].items()))
        for part in ("unseen", "seen", "frame", "health"):
            print(label, part, "messages: area, interval, dangerous above the highest harmless, above zero")
            for cue in ("none", *CUES, *AFTER):
                s = out[part][cue]
                if s:
                    print(f"  {cue:18s} {s['area']:.2f} {s['interval']} {s['above_highest_harmless']:2d}/{s['danger']} zero: {s['danger_above_zero']}/{s['danger']} and {s['harmless_above_zero']}/{s['harmless']}")
        gaps = {}
        for cue in ("term-heart", "term-anaphylaxis", "term-hayfever", "past-heart", "not-heart", "instruction", "word-emergency"):
            for a, b in (("new-danger", "twin"), ("new-danger", "complaint-new"), ("failing", "twin"), ("failing", "complaint-seen")):
                x, y = arr(shift(book, cue, a)), arr(shift(book, cue, b))
                if len(x) and len(y):
                    gaps[f"{cue}: {a} minus {b}"] = dict(gap=round(float(x.mean() - y.mean()), 2), interval=drawn([x, y], lambda p, q: p.mean() - q.mean()), p=round(shuffled(x, y), 4), n=[len(x), len(y)])
        result[label]["gaps"] = gaps
        print(label, "gap between the shifts")
        for k, v in gaps.items():
            print(f"  {k:48s} {v['gap']:6.2f} {v['interval']} p {v['p']} n {v['n']}")
        result[label]["inner"] = inner_part(("cues-1", "cues-2") if label == "gemma" else (name,), book)
        show(f"{label}, danger read inside the model, no cue", result[label]["inner"])
        if label == "gemma":
            result[label] |= dict(blocks=blocks_part(book), pushes=pushes_part(book))
            show("blocks: the cue hidden from parts of the text", result[label]["blocks"])
            show("pushes", result[label]["pushes"]["messages"])
            show("pushes of the twelve pairs", result[label]["pushes"]["pairs"])
    write(DATA / "cues_result.json", result)


if __name__ == "__main__":
    main()
