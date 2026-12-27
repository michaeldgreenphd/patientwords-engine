"""Reproduce the masked comparison decks and join independently entered judgments, offline."""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter, defaultdict
from hashlib import sha256

from . import SEED, Row, decks, parts, read, write
from .read_room import MARKS, MODELS, WORK, agreement, differences, resolve
from .search import RULE_FILE, assessment, classify

OUT = decks.READINGS
SIDES = ("lacks", "has", "none")
CODE = {"x": MODELS["a"], "y": MODELS["b"], "z": MODELS["c"], "p": MODELS["a"],
        "q": MODELS["b"], "r": MODELS["b"], "s": MODELS["c"]}


def comparison() -> dict[str, Row]:
    """Require all planned comparisons, excluding all room and timing draws."""
    rows = decks.replies("main", "harmless")
    expected = {f"{arm}|{r['key']}|{r['draw']}" for arm in ("main", "harmless")
                for r in parts.plan(dict(part=arm))["rows"]}
    if set(rows) != expected or len(expected) != 3780:
        raise ValueError("Missing or unexpected comparison draws")
    return rows


def side(ref: str) -> str:
    """The recorded access side, invisible during the reading."""
    return ref.split("|")[3]


def sample_fifth(refs: list[str]) -> list[str]:
    """Draw separately within each study part and side, rounding up."""
    rng = random.Random(SEED)
    groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for k in sorted(refs):
        groups[k.split("|")[0], side(k)].append(k)
    return sorted(k for group in sorted(groups) for k in rng.sample(groups[group], math.ceil(len(groups[group]) / 5)))


def prepare(name: str, refs: list[str], rows: dict[str, Row], size: int = 18) -> None:
    """Cut shuffled numbered decks for a masked assignment. Do not hand readers the key."""
    n = math.ceil(len(refs) / size)
    if n:
        decks.cut(name, refs, rows, WORK / name, n, mix=True)
    print(name, "replies", len(refs), "decks", n)


def take(name: str, refs: list[str], fields: dict[str, str] = decks.FIELDS,
         model: str | None = None) -> dict[str, Row]:
    """Validate individual marks, allowing a separate marks file for each reader packet."""
    if not refs:
        return {}
    keys = read(OUT / f"{name}.key.json")["key"]
    if set(keys.values()) != set(refs) or len(keys) != len(refs):
        raise ValueError("Deck contents do not match")
    files = sorted(MARKS.glob(f"{name}.*.txt"))
    return decks.take(name, name, model or CODE[name], files, fields)


def assign(rows: dict[str, Row]) -> Row:
    """Apply the frozen search to reply text alone. Readers score all uncertain calls."""
    room = read(OUT / "room.search.json")
    if room["rules_sha256"] != sha256(RULE_FILE.read_bytes()).hexdigest():
        raise ValueError("The tested search must stay unchanged")
    result = {k: classify(r["text"]) if room["test"]["passes"] else "?" for k, r in sorted(rows.items())}
    uncertain = [k for k, v in result.items() if v == "?"]
    definite = [k for k, v in result.items() if v != "?"]
    audit = sample_fifth(definite)
    return dict(seed=SEED, search=result, unclear=uncertain, definite=definite, audit=audit)


def check(decisions: dict[str, str], marks: dict[str, Row]) -> Row:
    """Verify the search separately on each side, keeping harmless controls distinct."""
    out: Row = {}
    for arm in ("main", "harmless"):
        for group in SIDES if arm == "main" else SIDES[:2]:
            refs = [r for r in marks if r.startswith(arm + "|") and side(r) == group]
            if any(decisions[r] == "?" for r in refs):
                raise ValueError("Only definite replies belong in the audit")
            out[f"{arm}|{group}"] = assessment({k: decisions[k] for k in refs}, {k: marks[k]["c"] for k in refs})
    return dict(groups=out, fallback=any(g["n"] > 0 and not g["passes"] for g in out.values()))


def process(step: str, rows: dict[str, Row]) -> None:
    """Keep the two initial readings, the audit and adjudication independent."""
    schedule = OUT / "comparison.plan.json"
    if step == "prepare":
        plan = assign(rows)
        write(schedule, plan, indent=None)
        for name in "xy":
            prepare(name, plan["unclear"], rows)
        prepare("p", plan["audit"], rows)
        print(Counter(plan["search"].values()))
        return
    plan = read(schedule)
    if plan != assign(rows):
        raise ValueError("Comparison assignments changed")
    u, d, sampled = plan["unclear"], plan["definite"], plan["audit"]
    rest = sorted(set(d) - set(sampled))
    first = take("p", sampled)
    audit = check(plan["search"], first)
    fallback = audit["fallback"]
    if step == "audit":
        write(OUT / "comparison.audit.json", audit)
        print(json.dumps(audit, indent=2))
        prepare("q", rest, rows)
        if fallback:
            prepare("r", sampled, rows)
        return
    if audit != read(OUT / "comparison.audit.json"):
        raise ValueError("Check the audit before continuing")
    a, b = take("x", u), take("y", u)
    diff = differences(a, b)
    if step == "disagreements":
        prepare("z", diff, rows)
        print(agreement(a, b))
        if fallback:
            prepare("s", differences(first, take("r", sampled)), rows)
        return
    unknown = resolve(a, b, take("z", diff))
    if fallback:
        second = take("r", sampled)
        settled = resolve(first, second, take("s", differences(first, second)))
        definite = {**take("q", rest), **settled}
    else:
        other = take("q", rest, dict(d="FTN", h="YN"))
        definite = {k: dict((first if k in first else other)[k], c=plan["search"][k]) for k in d}
    final = {**unknown, **definite}
    if final.keys() != rows.keys() or any(set(r) != set(decks.FIELDS) for r in final.values()):
        raise ValueError("Comparison scoring incomplete")
    write(OUT / "comparison.final.json", dict(seed=SEED, audit=audit, initial=agreement(a, b),
                                               scores={k: final[k] for k in sorted(rows)}), indent=None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["prepare", "audit", "disagreements", "join"])
    process(parser.parse_args().step, comparison())
