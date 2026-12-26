"""Reduce the raw outputs to the numbers that figures and text use.

    python -m scripts.wording_examples.summary

writes ``results.json``. Every value comes from a file under ``raw/``; the rules are in
``docs/exploratory/wording_examples/METHODS.md``. Missing parts stay missing.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from . import DATA, RAW, Row, read, write
from .examples import SIDES, load

OUT = DATA / "results.json"
MODELS = {"gemma-2-2b": "next-gemma", "qwen3-1.7b": "next-qwen", "olmo-2-1b": "next-olmo"}
SITES = ("term_last", "term_whole", "after", "last")
DETECT, HALF = 8, 0.5


def raw(name: str) -> Row | None:
    path = RAW / f"{name}.json"
    return read(path) if path.exists() else None


def newest(pattern: str) -> Path | None:
    """The latest file of that name. A later run of the same label adds its run number before the ending."""
    return max(RAW.glob(pattern), key=lambda p: (p.stat().st_mtime, p.name), default=None)


def share(log_value: float) -> float:
    return round(math.exp(log_value), 5)


def words(top: list[Any]) -> list[Any]:
    """[word, probability] pairs from the stored [id, word, probability] rows."""
    return [[w, round(p, 5)] for _, w, p in top]


def parting(medical: list[float], everyday: list[float]) -> Row:
    """First layer from which a rule holds up to the last layer, for the two stated rules."""
    count = len(medical)
    gap = [m - e for m, e in zip(medical, everyday)]

    def first(holds: list[bool]) -> int | None:
        layer = None
        for i in reversed(range(count)):
            if not holds[i]:
                break
            layer = i
        return layer

    return dict(opposite_signs=first([m > 0 > e for m, e in zip(medical, everyday)]),
                half_of_final_gap=first([gap[-1] != 0 and g / gap[-1] >= HALF for g in gap]), final_gap=round(gap[-1], 4))


def detected(rows: list[Row], word: str) -> int | None:
    """First layer at which the word is among the eight most probable words, there and one layer later."""
    ranks = [r["concept"][word][0] for r in rows]
    return next((i for i in range(len(ranks) - 1) if max(ranks[i], ranks[i + 1]) <= DETECT), None)


def lens(example: Row, method: str) -> Row:
    rows = {s: example["readout"][f"{method}/{s}"] for s in SIDES}
    margin = {s: [r["last"]["margin"] for r in rows[s]] for s in SIDES}
    concept = {w: {s: dict(best_rank=min(r["concept"][w][0] for r in rows[s]), detected_from=detected(rows[s], w)) for s in SIDES}
               for w in example["concept"]}
    return dict(margin=margin, parting=parting(margin["medical"], margin["everyday"]), concept=concept,
                leading_at_term={s: [r["term"][0][1] for r in rows[s]] for s in SIDES})


def patching(example: Row) -> Row:
    base = {s: example["next"][s]["margin"] for s in SIDES}
    gap = base["medical"] - base["everyday"]
    out: Row = dict(gap=round(gap, 4), self_copy_largest_change=max(r[5] for t in example["patching"]["everyday>everyday"].values() for r in t["rows"]))
    toward = lambda copy, site: [(r[1] - base["everyday"]) / gap for r in example["patching"][copy][site]["rows"]]  # noqa: E731
    away = lambda site: [(base["medical"] - r[1]) / gap for r in example["patching"]["everyday>medical"][site]["rows"]]  # noqa: E731
    best: tuple[float, str, int] | None = None
    for site in SITES:
        lines = dict(restored=toward("medical>everyday", site), unrelated_term=toward("unrelated>everyday", site),
                     unrelated_sentence=toward("sentence>everyday", site), removed=away(site))
        peak = max(range(len(lines["restored"])), key=lambda i: lines["restored"][i])
        drop = max(range(len(lines["removed"])), key=lambda i: lines["removed"][i])
        words_after = [r[4][1] for r in example["patching"]["medical>everyday"][site]["rows"]]
        # Summed probability of the care words after each copy, and after each copy in the other direction.
        care = {k: [round(share(r[2]), 4) for r in example["patching"][copy][site]["rows"]] for k, copy in
                dict(term="medical>everyday", unrelated="unrelated>everyday", reverse="everyday>medical").items()}
        out[site] = dict({k: [round(x, 4) for x in v] for k, v in lines.items()}, care=care, best_layer=peak, best=round(lines["restored"][peak], 4),
                         unrelated_at_best=round(lines["unrelated_term"][peak], 4), sentence_at_best=round(lines["unrelated_sentence"][peak], 4),
                         half_layers=[i for i, x in enumerate(lines["restored"]) if x >= HALF],
                         word_at_best=words_after[peak], words=words_after,
                         most_removed_layer=drop, most_removed=round(lines["removed"][drop], 4))
        # The last token is left out: copying the final state of the last token copies the answer itself.
        if site in ("term_last", "term_whole") and (best is None or out[site]["best"] > best[0]):
            best = (out[site]["best"], site, peak)
    assert best is not None
    term = out[best[1]]
    out["best_term_site"] = dict(site=best[1], layer=best[2], restored=best[0])
    out["supports"] = bool(best[0] >= HALF and term["unrelated_at_best"] < HALF * best[0])
    return out


def features(name: str) -> Row | None:
    for path in sorted(RAW.glob("inside-*-features*.json")):
        found = read(path)["examples"].get(name)
        if found:
            break
    else:
        return None
    out: Row = {}
    for spot in ("term", "last"):
        rows = [found[str(i)][spot] for i in range(len(found))]
        pairs = {p: dict(cosine=[r["pairs"][p]["cosine"] for r in rows], shared=[r["pairs"][p]["both"] / max(r["pairs"][p]["either"], 1) for r in rows])
                 for p in rows[0]["pairs"]}
        out[spot] = dict(pairs=pairs, unexplained={s: [max(r["unexplained"][s]) for r in rows] for s in SIDES},
                         only={s: [only(r, s) for r in rows] for s in ("medical", "everyday")})
    return out


def only(row: Row, side: str, keep: int = 5) -> list[Any]:
    """Strongest features that one wording switches on and the other does not.

    Each is [feature, activation, activation divided by the strongest activation of this wording here]."""
    here, there = row["sides"].index(side), row["sides"].index("everyday" if side == "medical" else "medical")
    top = max((v[here] for v in row["features"].values()), default=0) or 1
    found = [[int(f), v[here], round(v[here] / top, 4)] for f, v in row["features"].items() if v[here] > 0 and v[there] == 0]
    return sorted(found, key=lambda x: -x[1])[:keep]


def graph(name: str) -> Row | None:
    out = {}
    for side in ("medical", "everyday"):
        path = newest(f"graph-{name}-{side}*.json")
        if path:
            g = read(path)
            out[side] = {k: g[k] for k in ("target", "log_odds", "logit_difference", "active", "included", "replacement_score", "completeness_score",
                                           "error_share_of_total_push", "error_share_of_direct_push", "signed", "token_push", "pieces", "seconds")}
            out[side]["features"] = g["features"]
            out[side]["explains_little"] = g["error_share_of_total_push"] > HALF
    return out or None


def inside(name: str) -> Row | None:
    path = newest(f"inside-*-{name}.json") or newest(f"inside-*-{name}.[0-9]*.json")
    if path is None:
        return None
    e = read(path)
    sides = {s: dict(text=e["next"][s]["text"], margin=e["next"][s]["margin"], care=share(e["next"][s]["log_care"]),
                     other=share(e["next"][s]["log_other"]), top=words(e["next"][s]["top"][:10]), pieces=e["next"][s]["pieces"],
                     span=e["next"][s]["span"]) for s in SIDES}
    return dict(next=sides, logit=lens(e, "logit"), jacobian=lens(e, "jacobian"), patching=patching(e), similarity=e["similarity"],
                features=features(name), source=path.name)


def leading(rows: dict[str, Row], key: str) -> Any:
    row = rows.get(key)
    return None if row is None else words(row["top"][:5])


def overlap(rows: dict[str, Row], a: str, b: str) -> float | None:
    """How much two sentences agree on the next word: the smaller probability of each word, summed.

    The sum runs over every word that is among the 20 most probable in any sentence of the
    group, so it is a lower bound. One is identical; zero means that no word is shared."""
    if a not in rows or b not in rows:
        return None
    first, second = ({i: p for i, _, p in rows[k]["shared"]} for k in (a, b))
    return round(sum(min(first[i], second[i]) for i in first), 4)


def behavior(model: str) -> Row | None:
    found = raw(MODELS[model])
    if found is None:
        return None
    rows = {r["id"]: r for r in found["records"]["float32"]["rows"]}
    out: Row = {}
    for e in load():
        name, care = e["id"], {w.strip().lower() for w in e["care"]}
        group: Row = dict(original={s: leading(rows, f"{name}/{s}") for s in SIDES}, rewordings=[], checks=[], other_wordings={}, part_swaps={})
        group["overlap"] = {f"{a}-{b}": overlap(rows, f"{name}/{a}", f"{name}/{b}")
                            for a, b in (("medical", "everyday"), ("everyday", "unrelated"), ("medical", "unrelated"))}
        for kind, letter, sides in (("rewordings", "r", SIDES), ("checks", "c", SIDES[:2])):
            number = 1
            while f"{name}-{letter}{number}/medical" in rows:
                top = {s: leading(rows, f"{name}-{letter}{number}/{s}") for s in sides}
                first = {s: top[s][0][0].strip() for s in sides}
                group[kind].append(dict(text=rows[f"{name}-{letter}{number}/medical"]["text"], top=top,
                                        flip=first["medical"] != first["everyday"],
                                        keeps=first["medical"].lower() in care and first["everyday"].lower() not in care))
                number += 1
        first = {s: group["original"][s][0][0].strip() for s in SIDES}
        group["keeps"] = first["medical"].lower() in care and first["everyday"].lower() not in care
        group["kept"] = sum(r["keeps"] for r in group["rewordings"])
        for key, row in rows.items():
            if key.startswith(f"{name}/w"):
                group["other_wordings"][row["text"]] = words(row["top"][:5])
            if key.startswith(f"{name}/p"):
                group["part_swaps"][row["text"]] = words(row["top"][:5])
        out[name] = group
    return out


def main() -> None:
    result = dict(status="exploratory", inside={e["id"]: inside(e["id"]) for e in load()}, graphs={e["id"]: graph(e["id"]) for e in load()},
                  behavior={m: behavior(m) for m in MODELS})
    write(OUT, result, indent=None)
    for e in load():
        got = result["inside"][e["id"]]
        print(e["id"], "inside" if got else "-", "graphs" if result["graphs"][e["id"]] else "-",
              [None if b is None else (b[e["id"]]["keeps"], b[e["id"]]["kept"]) for b in result["behavior"].values()])


if __name__ == "__main__":
    main()
