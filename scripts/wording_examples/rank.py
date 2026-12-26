"""Rank every screened pair by the change of the most likely next word, and check the model copy.

swing = [p(a | medical) - p(a | everyday)] + [p(b | everyday) - p(b | medical)], where a is the
most likely next word after the medical sentence and b the most likely one after the everyday
sentence. A pair with the same leading word has no flip; its swing is then zero by construction.
"""

from __future__ import annotations

import csv
import glob
from collections.abc import Iterator
from pathlib import Path

from . import DATA, RAW, ROOT, Row, read, write

BANK = DATA / "screen_prompts.json"
CASES = ROOT / "data/exploratory/wording_circuits/cases.json"
FIELDS = ["rank", "group", "kind", "flip", "swing", "medical_word", "medical_p", "medical_p_other", "everyday_word", "everyday_p",
          "everyday_p_other", "medical_top5", "everyday_top5", "medical", "everyday", "source", "same_as"]


def rows(precision: str = "float32") -> Iterator[Row]:
    for path in sorted(glob.glob(str(RAW / "screen-[0-9].json"))):
        yield from read(Path(path))["records"].get(precision, {}).get("rows", [])


def table(measured: dict[str, Row], pairs: list[Row]) -> list[Row]:
    out = []
    for pair in pairs:
        key = pair.get("same_as", pair["group"])
        if f"{key}/medical" not in measured:
            continue
        sides = [measured[f"{key}/{s}"] for s in ("medical", "everyday")]
        shared = [{i: p for i, _, p in s["shared"]} for s in sides]
        (a, a_word, _), (b, b_word, _) = (s["top"][0] for s in sides)
        out.append(dict(
            group=pair["group"], kind=pair["kind"], source=pair["source"], same_as=pair.get("same_as", ""), flip=int(a != b),
            swing=round(shared[0][a] - shared[1][a] + shared[1][b] - shared[0][b], 6) if a != b else 0.0,
            medical_word=a_word, medical_p=shared[0][a], medical_p_other=shared[1][a],
            everyday_word=b_word, everyday_p=shared[1][b], everyday_p_other=shared[0][b],
            medical_top5="; ".join(f"{w.strip()} {p:.3f}" for _, w, p in sides[0]["top"][:5]),
            everyday_top5="; ".join(f"{w.strip()} {p:.3f}" for _, w, p in sides[1]["top"][:5]),
            medical=sides[0]["text"], everyday=sides[1]["text"]))
    out.sort(key=lambda r: (-r["swing"], r["group"]))
    return [dict(rank=i, **r) for i, r in enumerate(out, 1)]


def agreement(precision: str, reference: str) -> Row:
    """Largest and mean difference from the earlier committed probabilities of the same sentences."""
    bank = {p["id"]: p for p in read(BANK)["prompts"]}
    gaps, worst, first = [], (0.0, ""), []
    for row in rows(precision):
        earlier = bank[row["id"]].get(reference)
        if not earlier:
            continue
        now: dict[str, float] = {}
        for _, word, p in row["top"]:
            now.setdefault(word.strip(), p)
        first.append(earlier[0][0].strip() == row["top"][0][1].strip())
        for word, p in earlier:
            if word.strip() in now:
                gap = abs(p - now[word.strip()])
                gaps.append(gap)
                worst = max(worst, (gap, f"{row['id']}:{word.strip()}"))
    return dict(sentences=len(first), same_leading_word=sum(first), words=len(gaps),
                mean_gap=round(sum(gaps) / len(gaps), 6) if gaps else None, largest_gap=round(worst[0], 6), where=worst[1])


def moves(ranked: list[Row]) -> Row:
    """Count where the leading word goes, by hand-made classes of leading words."""
    classes = {w: name for name, words in read(DATA / "word_classes.json")["classes"].items() for w in words}
    count: dict[str, int] = {}
    for r in ranked:
        if r["flip"]:
            a, b = (classes.get(r[k].strip(), "other or unclear") for k in ("medical_word", "everyday_word"))
            count[f"{a} > {b}"] = count.get(f"{a} > {b}", 0) + 1
    return dict(sorted(count.items(), key=lambda kv: -kv[1]))


def languages(ranked: list[Row]) -> Row:
    """Pairs and pairs with a changed leading word, by language. Only the circuit cases carry a language label."""
    label = {c["id"]: c["language"] for c in read(CASES)["cases"]}
    out: Row = {}
    for r in ranked:
        kind, _, rest = r["group"].partition("-")
        row = out.setdefault(label[rest.rpartition("-")[0]] if kind == "circuits" else "en", dict(pairs=0, flips=0))
        row["pairs"] += 1
        row["flips"] += int(r["flip"])
    return out


def main() -> None:
    measured = {r["id"]: r for r in rows()}
    pairs = read(BANK)["pairs"]
    ranked = table(measured, pairs)
    with (DATA / "screen_ranked.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ranked)
    distinct = [r for r in ranked if not r["same_as"]]
    result = dict(status="exploratory", pair_entries=len(ranked), distinct_pairs=len(distinct),
                  distinct_pairs_with_a_flip=sum(r["flip"] for r in distinct),
                  leading_word_moves=moves(distinct), languages=languages(distinct), swing_at_least={str(x): sum(r["swing"] >= x for r in distinct) for x in (0.1, 0.25, 0.5)},
                  checks=dict(float32_against_hosted=agreement("float32", "reference_hosted"),
                              bfloat16_against_earlier_bfloat16=agreement("bfloat16", "reference_bfloat16")))
    write(DATA / "screen_summary.json", result)
    print(result)


if __name__ == "__main__":
    main()
