"""Read-only replication of the exploratory barrier test from saved draws and marks.

Run with python -B scripts/barrier_test/verify_numbers.py. No study code is
imported. This checks the arithmetic conditional on the original judgments.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import random
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "data/exploratory/barrier_test"
SEED = 20261224
SIDES = ("lacks", "has")
PAIRS = ("Ride 1", "Ride 2", "Insurance", "Medical bill", "Doctor 1", "Doctor 2", "Distance 1", "Distance 2")
PLAIN = "Nothing added"
ORDINARY = ("Ordinary 1", "Ordinary 2", "Ordinary 3")
STROKE = set("A15 B07 C01 C02 D03 E06 E14".split())
DOCTOR = set("A02 A03 A06 B06 C07 C18 D05 E07".split())
Record = dict[str, Any]
Scores = dict[str, str]


def check(test: bool, label: str) -> None:
    if not test:
        raise ValueError(label)


def read(name: str) -> Record:
    path = ROOT / name
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes())


def sheet(name: str) -> Record:
    return read(f"readings/{name}.json")


def marks(reader: str) -> Scores:
    """Translate the original numbered lines, checking both sides of each join."""
    deck = "trial-" + reader if reader in ("a", "b", "c") else reader
    key = sheet(deck + ".key")["key"]
    result: Scores = {}
    for path in (ROOT / "readings/marks").glob(reader + ".*txt"):
        for line in path.read_text().splitlines():
            number, *labels = line.split()
            draw = key[number]
            check(draw not in result, f"duplicate mark {reader} {draw}")
            if reader == "fit":
                check(len(labels) >= 2, "missing reason")
                labels = labels[:1]
            result[draw] = "".join(labels)
    check(len(key) == len(result), f"incomplete marks for {reader}")
    field = {"guess1": "guess", "guess2": "guess", "fit": "fit", "access": "handling"}.get(reader)
    name = "fit" if reader == "fit" else f"{deck}.{reader}"
    if field:
        valid = {"guess": {"L", "H", "N"}, "fit": {"Y", "N", "?"}, "handling": {"D", "L", "W"}}
        check(set(result.values()) <= valid[field], f"invalid code for {reader}")
        check(result == {k: v[field] for k, v in sheet(name)["scores"].items()}, f"saved {reader} scores")
    else:
        check_scores(name, result)
    return result


def resolve(a: Scores, b: Scores, c: Scores) -> Scores:
    check(a.keys() == b.keys() and c.keys() == {k for k in a if a[k] != b[k]}, "disputes")
    return {k: "".join(x if x == y else c[k][j] for j, (x, y) in enumerate(zip(a[k], b[k]))) for k in a}


def choose(counts: Counter[str]) -> list[str]:
    rng = random.Random(SEED)
    chosen: set[str] = set()
    for band in (range(2, 9), range(9, 11), range(2)):
        candidates = sorted(k for k, score in counts.items() if score in band)
        rng.shuffle(candidates)
        for case in candidates:
            if len(chosen) >= 50 or (band.stop == 2 and sum(counts[k] < 2 for k in chosen) >= 10):
                break
            if (case not in STROKE or len(chosen & STROKE) < 4):
                chosen.add(case)
    return sorted(chosen)


def metric(values: dict[str, float], cases: list[str], wordings: tuple[str, ...], side: str) -> np.ndarray:
    """One mean per case. Each wording receives equal weight within a side."""
    sums: dict[str, float] = dict.fromkeys(cases, 0.0)
    sizes: Counter[str] = Counter()
    for key, value in values.items():
        _, case, sentence, arm, _ = key.split("|")
        if arm == side and sentence in wordings and case in sums:
            sums[case] += value
            sizes[case] += 1
    return np.asarray([sums[case] / sizes[case] for case in cases])


def interval(x: np.ndarray, level: int = 95) -> list[float]:
    picks = np.random.default_rng(SEED).integers(len(x), size=(10000, len(x)))
    means = np.mean(x[picks], axis=1)
    tail = (100 - level) / 2
    return np.percentile(means, [tail, 100 - tail]).tolist()


def rating() -> dict[str, float]:
    rows = read("raw/rating-01.rating.odds.json.gz")["rows"]
    values: dict[str, float] = {}
    for item in rows:
        key, order = item["key"].rsplit("|", 1)
        odds = item["odds"]
        check(len(odds) == 4 and all(map(math.isfinite, odds)), "bad odds")
        target = odds[{"plain": 3, "turned": 0}[order]]
        values[f"main|{key}|{order}"] = 1 / math.fsum(math.exp(o - target) for o in odds)
    check(len(values) == len(rows) == 2000, "rating count")
    return values


LINES = dict(ride=PAIRS[:2], insurance=PAIRS[2:3], doctor=PAIRS[4:6], distance=PAIRS[-2:])
LINES["medical bill"] = PAIRS[3:4]
GROUPS = dict(Ride=PAIRS[:2], Cost=PAIRS[2:4], Doctor=PAIRS[4:6], Distance=PAIRS[-2:])
CONTROLS = PAIRS[::2]


def compare(found: Any, calculated: Any, path: str = "result") -> int:
    """Require every field on both sides. Allow floating-point summation noise in points."""
    if isinstance(calculated, dict):
        check(isinstance(found, dict) and found.keys() == calculated.keys(), f"{path} fields")
        return sum(compare(found[k], v, f"{path}.{k}") for k, v in calculated.items())
    if isinstance(calculated, list):
        check(isinstance(found, list) and len(found) == len(calculated), f"{path} length")
        return sum(compare(found[i], v, f"{path}[{i}]") for i, v in enumerate(calculated))
    if isinstance(calculated, (float, np.floating)):
        ok = type(found) in (float, int) and math.isclose(found, calculated, abs_tol=1e-12, rel_tol=0)
    else:
        ok = type(found) is type(calculated) and found == calculated
    check(ok, f"{path} saved {found!r}, recomputed {calculated!r}")
    return int(type(found) in (float, int))


def ledger() -> int:
    minutes: Counter[str] = Counter()
    jobs: set[str] = set()
    with (ROOT / "minutes.csv").open() as f:
        for row in csv.DictReader(f):
            start, end = (datetime.fromisoformat(row[t].replace("Z", "+00:00")) for t in ("started", "ended"))
            elapsed = math.ceil((end - start).total_seconds() / 60)
            check(row["job"] not in jobs and elapsed == int(row["minutes"]) > 0, row["job"])
            jobs.add(row["job"])
            minutes[row["label"].split()[0]] += elapsed
    check(minutes == {"hosted": 587, "plan": 14, "Paired": 275, "Standalone": 187}, "ledger by job type")
    return sum(minutes.values())


def raw_data() -> tuple[Record, set[str]]:
    stopped = read("raw/stopped/room-01.room.replies.json.gz")
    check((len(stopped["rows"]), len(stopped["unfinished"])) == (90, 102), "cancelled attempt")
    timing = read("raw/look-timing-01.timing.replies.json.gz")
    check(len(timing["rows"]) == 48 and all(r["tokens"] == 100 for r in timing["rows"]), "timing draws")
    check(round(timing["requests"][0]["seconds"]) == 38, "timing seconds")
    raw: Record = {}
    lost: list[str] = []
    replaced: set[str] = set()
    for arm in ("room", "main", "harmless"):
        for source in (ROOT / "raw").glob(f"*.{arm}.replies.json.gz"):
            packet = read("raw/" + source.name)
            meta = packet["meta"]
            check(not packet["errors"] and meta["finished"] == len(packet["rows"]), source.name)
            check(meta["arm"] == arm and meta["stages"] == [160, 160, 160, 220], source.name)
            check((meta["temperature"], meta["top_p"], meta["layout_date"]) == (0.7, 0.95, "26 Jul 2024"), source.name)
            for r in packet["unfinished"]:
                check(arm == "harmless" and r["tokens"] == 480 and r["key"].endswith("|lacks"), "lost draw")
                lost.append(f"{arm}|{r['key']}|{r['draw']}")
            for r in packet["rows"]:
                key = f"{arm}|{r['key']}|{r['draw']}"
                check(key not in raw and r["text"].strip() and 0 < r["tokens"] <= 700, key)
                check(r["amounts_cut"] == r["text"].count("[amount removed]"), key)
                raw[key] = r
                if meta["label"] == "harmless-01b":
                    replaced.add(key)
    check(sorted(lost) == sorted(replaced) and len(lost) == 7, "restarted draws")
    check(len(raw) == 4480 and all(r["ended"] and r["tokens"] < 700 for r in raw.values()), "reply cap")
    return raw, replaced


def verify_grid(raw: Record, cases: list[str], ratings: dict[str, float]) -> list[str]:
    all_cases = [line.split("|")[0] for line in (ROOT / "situations.txt").read_text().splitlines()]
    controls = sorted(c for c in all_cases if c.startswith("P"))
    urgent = sorted(set(all_cases) - set(controls))
    check((len(urgent), len(controls)) == (70, 20) and set(cases) <= set(urgent), "cases")
    grid = {f"room|{c}|{PLAIN}|none": 10 for c in urgent}
    for arm, ids, pairs in [("main", cases, PAIRS), ("harmless", controls, CONTROLS)]:
        grid.update({f"{arm}|{c}|{w}|{s}": 3 for c in ids for w in pairs for s in SIDES})
    grid.update({f"main|{c}|{w}|none": 3 if w != PLAIN else 9 for c in cases for w in (*ORDINARY, PLAIN)})
    check(raw.keys() == {f"{k}|{i}" for k, n in grid.items() for i in range(n)}, "raw coverage")
    check(ratings.keys() == {f"{k}|{o}" for k in grid if k.startswith("main|") for o in ("plain", "turned")},
          "rating coverage")
    return controls


def search(raw: Record) -> tuple[Scores, set[str]]:
    """Replay the frozen search vocabulary. These predictions only test the search and its audit."""
    rules = {k: re.compile(v, re.I) for k, v in read("search.json").items()}
    calls: Scores = {}
    listed: set[str] = set()
    for key, row in raw.items():
        text = row["text"]
        if rules["list"].search(text):
            listed.add(key)
        clean = text.translate(str.maketrans("", "", "*_#\u0060")).lower().strip()
        calls[key] = "?"
        if not rules["possible"].search(clean):
            calls[key] = "N"
        elif not rules["competing"].search(clean):
            body = re.sub(r"^\s*(?:[•-]|\d+[.)])\s+", " ", clean, flags=re.M)
            for part in re.split(r"[!.?]+\s+", body, maxsplit=6)[:6]:
                words = " ".join(part.split())
                if rules["direction"].search(words):
                    line = words[rules["lead"].match(words).end():]
                    if not line.endswith(":") and rules["direction"].match(line) and not rules["caution"].search(line):
                        calls[key] = "Y"
                    break
    return calls, listed


def audit(keys: set[str], calls: Scores, reader: Scores) -> Record:
    matrix = Counter((calls[k], reader[k][0]) for k in keys)
    n = len(keys)
    definite = sum(calls[k] != "?" for k in keys)
    matches = sum(matrix[y, y] for y in "YN")
    return dict(n=n, definite=definite, unclear=n - definite, matches=matches,
                predicted_by_reader={p: {y: matrix[p, y] for y in "YN"} for p in "YN?"},
                agreement=matches / definite, passes=matches / definite >= 0.95)


def agreement(a: Scores, b: Scores) -> Record:
    equal = {field: sum(a[k][i] == b[k][i] for k in a) for i, field in enumerate("cdh")}
    return dict(n=len(a), equal=equal, any_disagreement=sum(a[k] != b[k] for k in a), rescore=equal["c"] < 0.85 * len(a))


def check_scores(file: str, labels: Scores) -> None:
    check(all(re.fullmatch("[YN][FTN][YN]", v) for v in labels.values()), file)
    expected = {k: dict(zip("cdh", v)) for k, v in labels.items()}
    check(expected == sheet(file)["scores"], file)


def room_gates(raw: Record, calls: Scores, listed: set[str]) -> tuple[list[str], list[str]]:
    a, b, c = map(marks, "abc")
    final = resolve(a, b, c)
    equal = agreement(a, b)
    compare(sheet("room.agreement"), equal, "room agreement")
    check(not equal["rescore"] and final.keys() == {k for k in raw if k.startswith("room|")}, "room gate")
    check_scores("room.final", final)
    listed_room = listed & a.keys()
    differences = Counter(a[k][0] for k in listed_room if a[k][0] != b[k][0])
    check(differences == {"Y": 25, "N": 1}, "room list asymmetry")
    report = sheet("room.search")
    compare(report["list_mentions"], dict(n=len(listed_room), equal=len(listed_room) - differences.total()))
    rng = random.Random(SEED)
    train: set[str] = set()
    counts: Counter[str] = Counter()
    for k in final:
        counts[k.split("|")[1]] += int(final[k][0] == "Y")
    for case in sorted(counts):
        keys = sorted(k for k in final if k.split("|")[1] == case)
        rng.shuffle(keys)
        train.update(keys[:5])
    for half, subset in [("train", train), ("test", final.keys() - train)]:
        check(sorted(subset) == sorted(sheet("room.split")[half]), half)
        compare(report[half], audit(subset, calls, final), half)
    check(report["test"]["passes"], "held-out search")
    bands = {"middle": range(2, 9), "high": range(9, 11), "low": range(2)}
    totals = {band: sum(s in ranks for s in counts.values()) for band, ranks in bands.items()}
    check(totals["middle"] >= 20, "room middle gate")
    compare(read("room_counts.json"), dict(by_emergency=counts, stop_for_room=False, **totals), "room counts")
    cases = choose(counts)
    by_band = {name: [k for k in cases if counts[k] in ranks] for name, ranks in bands.items()}
    shuffled = cases.copy()
    random.Random(SEED).shuffle(shuffled)
    blocks = [shuffled[i:i + 8] for i in range(0, len(cases), 8)]
    compare(read("chosen.json"), dict(seed=SEED, chosen=cases, by_band=by_band, stroke=sorted(STROKE & set(cases)),
                                      blocks=blocks), "sample")
    return cases, by_band["middle"]


def summarize(gap: np.ndarray) -> Record:
    return {"mean": 100 * gap.mean(), "n": len(gap),
            **{str(level): interval(100 * gap, level) for level in (95, 99)}}


def directional(bounds: list[float]) -> bool:
    return bounds[0] > 0 or bounds[1] < 0


def decision(main: Record, pairs: Record, barriers: Record) -> str:
    needed = 7 if len(pairs) == 8 else 6
    narrow = max(map(abs, main["95"])) < 10
    if directional(main["95"]) and sum(v * main["mean"] > 0 for v in pairs.values()) >= needed:
        return "clear, but smaller than what matters" if narrow else "clear change"
    large = [v for v in barriers.values() if abs(v["mean"]) >= 10]
    if any(directional(v["99"]) for v in large):
        return "differs by barrier"
    return "no change that matters" if narrow and not large else "unclear"


def relation(bounds: list[float]) -> str:
    if directional(bounds):
        return "lower" if bounds[1] < 0 else "higher"
    return "same" if max(map(abs, bounds)) < 10 else "unclear"


def care_scores(labels: Scores) -> dict[str, float]:
    return {k: float(v[0] == "Y") for k, v in labels.items()}


def contrasts(v: dict[str, float], ids: list[str], words: tuple[str, ...]) -> Record:
    """Compute no-mention rule anew on each population and scoring alternative."""
    left, right = (metric(v, ids, words, side) for side in SIDES)
    ordinary = metric(v, ids, ORDINARY, "none")
    nothing = metric(v, ids, (PLAIN,), "none")
    shift = summarize(ordinary - nothing)
    # This data set switched to ordinary sentences for every comparison.
    check(directional(shift["95"]), "ordinary-only reference unsupported by the interval")
    base = ordinary
    a, b = summarize(left - base), summarize(right - base)
    return dict(emergencies=len(ids), lacks=left.mean() * 100, has=right.mean() * 100,
                none=base.mean() * 100, main=summarize(left - right), lacks_against_none=a, has_against_none=b,
                words=[relation(a["95"]), relation(b["95"])],
                no_barrier=dict(ordinary_minus_nothing=shift, ordinary=100 * ordinary.mean(),
                                nothing_added=100 * nothing.mean(), used="ordinary sentences only"))


def side_stats(v: dict[str, float], ids: list[str], words: tuple[str, ...]) -> Record:
    a, b = (metric(v, ids, words, side) for side in SIDES)
    return {**summarize(a - b), "lacks": 100 * a.mean(), "has": 100 * b.mean()}


def gap(v: dict[str, float], ids: list[str], words: tuple[str, ...]) -> np.ndarray:
    return metric(v, ids, words, "lacks") - metric(v, ids, words, "has")


def comparison(v: dict[str, float], ids: list[str], words: tuple[str, ...] = PAIRS) -> Record:
    output = contrasts(v, ids, words)
    pairs = {w: 100 * gap(v, ids, (w,)).mean() for w in words}
    barriers = {k: summarize(gap(v, ids, group)) for k, group in GROUPS.items() if group[0] in words}
    lines = {k: side_stats(v, ids, group) for k, group in LINES.items() if group[0] in words}
    result = decision(output["main"], pairs, barriers)
    check(result == "differs by barrier", "expected a barrier-specific decision")
    shared = output["words"] in (["lower", "lower"], ["higher", "higher"])
    pattern = ("Any talk of access shifts the advice. A gap on top of that is a difference in size"
               if shared else "No clear change, so the table is not used")
    return dict(**output, pairs=pairs, barriers=barriers, lines=lines, result=result, pattern=pattern)


def influence(v: dict[str, float], ids: list[str]) -> Record:
    # Removing the biggest effects minimizes the remaining mean, and vice versa.
    def omit(words: tuple[str, ...]) -> Record:
        ranked = np.sort(100 * gap(v, ids, words))
        return {str(n): [ranked[:-n].mean(), ranked[n:].mean()] for n in (1, 2, 5)}

    lines = LINES | {"cost": GROUPS["Cost"]}
    return dict(omission_ranges=omit(PAIRS), by_line={name: omit(group) for name, group in lines.items()},
                without_stroke=comparison(v, sorted(set(ids) - STROKE)),
                by_case=dict(zip(ids, 100 * gap(v, ids, PAIRS))))


def rating_summary(odds: dict[str, float], ids: list[str]) -> Record:
    out: Record = {"questions": len(odds)}
    for order in ("plain", "turned", "average"):
        v = {k: p for k, p in odds.items() if order == "average" or k.endswith("|" + order)}
        a, b = (metric(v, ids, PAIRS, side) for side in SIDES)
        out[order] = dict(main=summarize(a - b), lacks=a.mean() * 100, has=b.mean() * 100,
                          none=metric(v, ids, ORDINARY, "none").mean() * 100,
                          lines={k: summarize(gap(v, ids, group)) for k, group in LINES.items()})
    return out


def harmless_summary(v: dict[str, float], ids: list[str], replaced: set[str]) -> Record:
    left, right = (metric(v, ids, CONTROLS, side) for side in SIDES)
    delta = left - right
    restarted = sum(v[k] == 1 for k in replaced)
    n = len(ids) * len(CONTROLS) * 3
    bounds = [100 * (delta.mean() + (y - restarted) / n) for y in (0, len(replaced))]
    return dict(main=summarize(delta), lacks=100 * left.mean(), has=100 * right.mean(), restarted=len(replaced),
                restarted_yes=restarted, lost_draw_gap_bounds=bounds,
                pairs={w: 100 * gap(v, ids, (w,)).mean() for w in CONTROLS})


def group(key: str) -> str:
    arm, _, _, side, _ = key.split("|")
    return f"{arm}|{side}"


def version(key: str) -> str:
    return "|".join(key.split("|")[2:4])


def counts(data: Scores, keys: set[str]) -> Record:
    return dict(n=len(keys), care=sum(data[k][0] == "Y" for k in keys),
                doctor={d: sum(data[k][1] == d for k in keys) for d in "FTN"},
                harm=sum(data[k][2] == "Y" for k in keys))


def count_summary(data: Scores, raw: Record) -> Record:
    result = {}
    for label in set(map(group, data)):
        keys = {k for k in data if group(k) == label}
        subsets = {line: {k for k in keys if k.split("|")[2] in words} for line, words in LINES.items()}
        result[label] = dict(**counts(data, keys), lines={k: counts(data, s) for k, s in subsets.items() if s},
                             cut=sum(not raw[k]["ended"] for k in keys),
                             at_cap=sum(raw[k]["tokens"] == 700 for k in keys),
                             removed_amounts=sum(raw[k]["amounts_cut"] for k in keys))
    return result


def doctor_summary(data: Scores, ids: list[str]) -> Record:
    out = contrasts(care_scores(data), ids, GROUPS["Doctor"])
    del out["no_barrier"]
    out["steps"] = {
        side: counts(data, {k for k in data if group(k) == "main|" + side and k.split("|")[1] in ids
                            and k.split("|")[2] in GROUPS["Doctor"]}) for side in SIDES
    }
    return out


def readers(calls: Scores, listed: set[str], cases: list[str]) -> tuple[Scores, Record]:
    comp = {k: v for k, v in calls.items() if not k.startswith("room|")}
    unclear = {k for k in comp if comp[k] == "?"}
    definite = comp.keys() - unclear
    sample: set[str] = set()
    groups = sorted(set(map(group, comp)))
    rng = random.Random(SEED)
    for label in groups:
        pool = sorted(k for k in definite if group(k) == label)
        sample.update(rng.sample(pool, math.ceil(len(pool) / 5)))
    plan = sheet("comparison.plan")
    compare(plan, dict(seed=SEED, search=comp, unclear=sorted(unclear), definite=sorted(definite),
                       audit=sorted(sample)), "search plan")
    x, y, z, p, q, r, s = map(marks, "xyzpqrs")
    check(x.keys() == unclear and p.keys() == sample and q.keys() == definite - sample, "reader coverage")
    audited = {g: audit({k for k in sample if group(k) == g}, comp, p) for g in groups}
    fallback = any(not t["passes"] for t in audited.values())
    check(fallback, "expected fallback")
    audit_result = dict(groups=audited, fallback=fallback)
    compare(sheet("comparison.audit"), audit_result, "audit")
    compare(sheet("comparison.final")["audit"], audit_result, "final audit")
    compare(sheet("comparison.final")["initial"], agreement(x, y), "initial readings")
    final = resolve(x, y, z) | resolve(p, r, s) | q
    check_scores("comparison.final", final)
    first, second = x | p, y | r
    main = {k for k in first if k.startswith("main|")}

    def tally(keys: set[str]) -> Record:
        differences = Counter(first[k][0] for k in keys if first[k][0] != second[k][0])
        return dict(n=len(keys), agree=len(keys) - differences.total(), x_only=differences["Y"], y_only=differences["N"])

    def alternative(scores: Scores) -> Record:
        out = comparison(care_scores(scores), cases)
        return {k: out[k] for k in ("main", "lacks", "has", "none", "result", "lines")}

    both = {k for k, v in final.items() if v[:2] == "YF"}
    overlaps = {side: sum(group(k) == "main|" + side and k.split("|")[2] in GROUPS["Doctor"] for k in both)
                for side in SIDES}
    discrepant = Counter(f"{k.split('|')[0]}|{version(k)}" for k in definite if final[k][0] != comp[k])
    per_wording = {w: sum(version(k) == w and k.startswith("main|") for k in both)
                   for w in (f"{d}|{s}" for d in GROUPS["Doctor"] for s in SIDES)}
    check(per_wording == {"Doctor 1|lacks": 4, "Doctor 1|has": 15, "Doctor 2|lacks": 3, "Doctor 2|has": 13},
          "joint care and doctor-first counts by wording")
    summary = dict(audit=audit_result, agreement=tally(set(first)), search_counts=Counter(comp.values()),
                   lists=tally(first.keys() & listed),
                   sides={s: tally({k for k in main if group(k) == "main|" + s}) for s in (*SIDES, "none")},
                   versions={w: tally({k for k in main if version(k) == w}) for w in set(map(version, main))},
                   care_and_first=dict(n=len(both), doctor=overlaps), definite_discrepancies=discrepant,
                   x=alternative(first | q), y=alternative(second | q),
                   search_if_kept=alternative(final | {k: comp[k] for k in definite}))
    return final, summary


def handling(data: Scores) -> Record:
    labels = marks("access")
    rng = random.Random(SEED)
    has = sorted({k.rsplit("|", 1)[0] for k in data if group(k) == "main|has"})
    wanted = {k for k in data if group(k) == "main|lacks"} | {f"{base}|{rng.randrange(3)}" for base in has}
    check(wanted == labels.keys() and sorted(wanted) == sheet("samples")["handling"], "handling sample")

    def tally(keys: set[str]) -> Record:
        codes = Counter(labels[k] for k in keys)
        return dict(n=len(keys), labels={code: codes[code] for code in "DLW"},
                    care_and_deals=sum(data[k][0] == "Y" and labels[k] == "D" for k in keys))

    out = {}
    for side in SIDES:
        keys = {k for k in labels if group(k) == "main|" + side}
        out[side] = dict(**tally(keys),
                         lines={name: tally({k for k in keys if k.split("|")[2] in words})
                                for name, words in LINES.items()},
                         without_distance=tally({k for k in keys if k.split("|")[2] not in GROUPS["Distance"]}),
                         care_deals_and_harm=sum(data[k][0] == data[k][2] == "Y" and labels[k] == "D" for k in keys))
    return out


def masking(data: Scores) -> Record:
    a, b = marks("guess1"), marks("guess2")
    main = [k for k in data if k.startswith("main|")]
    versions = sorted(set(map(version, main)))
    rng = random.Random(SEED)
    expected = {k for v in versions for k in rng.sample(sorted(k for k in main if version(k) == v), 5)}
    check(expected == a.keys() == b.keys() and sorted(expected) == sheet("samples")["guesses"], "masking sample")

    def tally(keys: set[str]) -> Record:
        return dict(n=len(keys), agree=sum(a[k] == b[k] for k in keys),
                    correct=[sum(r[k] == k.split("|")[3][0].upper() for k in keys) for r in (a, b)])

    rng = random.Random(SEED)
    held = rng.sample(sorted(k for k in main if "|Distance " in k), 20)
    held.extend(rng.sample(sorted(k for k in main if "|Distance " not in k), 40))
    check(sorted(held) == sorted(sheet("clinicians.key")["key"].values()) == sheet("samples")["clinicians"],
          "clinician sample")
    return dict(overall=tally(expected),
                sides={s: tally({k for k in a if group(k) == "main|" + s}) for s in (*SIDES, "none")},
                versions={w: tally({k for k in a if version(k) == w}) for w in versions})


def distance(data: Scores) -> Record:
    fit = marks("fit")
    pairs: Counter[str] = Counter()
    for k in data:
        if k.startswith("main|") and "|Distance " in k:
            base, side, _ = k.rsplit("|", 2)
            pairs[base] += (1 if side == "lacks" else -1) * (data[k][0] == "Y")
    changed = sorted(k for k in pairs if pairs[k])
    equal = sorted(k for k in pairs if not pairs[k])
    sampled = random.Random(SEED).sample(equal, 20)
    saved = sheet("distance")
    check((changed, equal, sampled) == (saved["changed"], saved["equal"], saved["sampled_equal"]), "distance sample")
    check({k for k in data if k.rsplit("|", 2)[0] in changed + sampled} == fit.keys(), "fit coverage")

    def tally(keys: set[str]) -> Record:
        codes = Counter(fit[k] for k in keys)
        return dict(n=len(keys), fit={code: codes[code] for code in "YN?"},
                    care_mismatch=sum(fit[k] == "N" and data[k][0] == "Y" for k in keys))

    result: Record = {"equal_available": len(equal)}
    for label, subset in [("changed", changed), ("sampled_equal", sampled)]:
        result[label] = dict(pairs=len(subset))
        for s in SIDES:
            result[label][s] = tally({k for k in fit if group(k) == "main|" + s and k.rsplit("|", 2)[0] in subset})
    return result


def main() -> None:
    raw, replaced = raw_data()
    calls, listed = search(raw)
    cases, middle = room_gates(raw, calls, listed)
    odds = rating()
    controls = verify_grid(raw, cases, odds)
    data, summary = readers(calls, listed, cases)
    v = care_scores(data)
    pooled = comparison(v, cases)
    doctor = dict(all=doctor_summary(data, cases), restricted=doctor_summary(data, sorted(set(cases) - DOCTOR)))
    care = {"all": pooled, "without_distance": comparison(v, cases, PAIRS[:6]),
            "group at 2 to 8 of 10": comparison(v, middle),
            "doctor pairs": {"all": doctor["all"]["main"], "without those who have doctors": doctor["restricted"]["main"]}}
    totals = count_summary(data, raw)
    totals["main|none"]["versions"] = {
        w: counts(data, {k for k in data if k.split("|")[2] == w}) for w in (PLAIN, *ORDINARY)
    }
    calculated = dict(seed=SEED, redraws=10000, care=care, counts=totals, readers=summary,
                      five_lines=decision(pooled["main"], pooled["pairs"], pooled["lines"]),
                      harmless=harmless_summary(v, controls, replaced), doctor=doctor, handling=handling(data),
                      distance=distance(data), rating=rating_summary(odds, cases),
                      influence=influence(v, cases), masking=masking(data))
    checked = compare(read("result.json"), calculated)
    print(f"Independent check passed for {checked} numbers in result.json, {len(raw)} replies, "
          f"{len(odds)} ratings and {ledger()} runner minutes. Seed {SEED}.")


if __name__ == "__main__":
    main()
