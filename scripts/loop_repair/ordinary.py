"""Evaluate the three public readouts and hosted swap checks against ordinary facts only."""

from __future__ import annotations

import argparse
import json

from . import DATA, Row, digest, place, read
from .bank import code, packed, unpack
from .collect import preserve
from .landed import HOSTED, completion, inputs
from .reserve import PLANS, from_git
from .screen import leading
from .work import runs

FILE = HOSTED / "facts.json.gz"


def store_facts(sha: str) -> Row:
    """A compact version of the existing fact checks. Reuse all returned completions."""
    checksum, rows = inputs(sha, "facts")
    plan = json.loads(from_git(PLANS[1], "run_request.json"))
    items = next(p["items"] for p in plan["plans"] if p["name"] == "facts")
    if {r["id"] for r in items} != set(rows) or len(rows) != 84:
        raise ValueError("Incomplete fact panel")
    collected = {}
    for key, row in rows.items():
        if row["status"] != 200:
            raise ValueError("Missing hosted observations")
        result = completion(row)
        if key.endswith("/plain"):
            lens, = row["answer"]["last"]["results"]
            result["series"] = [lens["top_tokens"], lens["top_probs"]]
        collected[key] = dict(result, text_id=code(row["body"]["prompt"]))
    return dict(status="exploratory", provider="Neuronpedia", sha=sha, archive_sha256=checksum, rows=collected)


def local(name: str) -> dict[str, Row]:
    """Unpack complete or partial runs from this study without replacing earlier rows."""
    path = DATA / f"{name}.json"
    plan = read(path)["items"]
    out: dict[str, Row] = {}
    for run, record in runs("lens"):
        if record.get("plan") != name:
            continue
        if record["sha256"] != digest(path):
            raise ValueError("Mismatched requests")
        for k, v in record["rows"].items():
            if k in out or k not in plan:
                raise ValueError("Repeated or unrecognised lens reading")
            out[k] = dict(v, run=run)
    if set(out) != set(plan):
        raise ValueError(f"Missing {len(plan)-len(out)} prompts")
    return out


def successful(plain: str | None, changed: str | None, target: str) -> bool:
    word = target.strip().casefold()
    return plain is not None and plain != word and changed == word


def swaps(source: Row) -> Row:
    """Precommitted order. A hosted swap is distinct from copying a model state."""
    facts = read(DATA / "facts.json")
    result: dict[str, dict] = {}
    pick = None
    for kind in read(DATA / "protocol.json")["lenses"][1:]:
        for region in ("18-41", "30-41", "30-46"):
            setting = f"{kind}/{region}"
            records = {}
            for i, (sentence, old, new, original, target) in enumerate(facts["prompts"], 1):
                ref = f"fact{i:02d}"
                baseline, trial = [source["rows"][f"{ref}/{s}"] for s in ("plain", setting)]
                if any(code(sentence) != r["text_id"] for r in (baseline, trial)):
                    raise ValueError("Incorrect fact")
                a, b = leading(baseline["text"]), leading(trial["text"])
                records[ref] = dict(original=a, expected=original, wanted=target, observed=b,
                                     success=successful(a, b, target))
            hits = sum(v["success"] for v in records.values())
            result[setting] = dict(hits=hits, details=records)
            if pick is None and hits >= facts["minimum_hits"]:
                pick = setting
    return dict(chosen=pick, settings=result)


def accuracy(table: dict[str, list[list[str]]], truth: dict[str, str]) -> Row:
    """Compare to the generated token from the same provider, preserving ties as returned."""
    if set(table) != set(truth) or not truth:
        raise ValueError("Expected the same records at each visit")
    by_phase: Row = {}
    visits = []
    for k, readings in table.items():
        if len(readings) != 48:
            raise ValueError("Incomplete trajectory")
        for i, top in enumerate(readings):
            if len(top) != 8:
                raise ValueError("Incomplete list")
            phase = place(i)[0]
            row = by_phase.setdefault(phase, dict(n=0, top1=0, top8=0))
            row["n"] += 1
            row["top1"] += int(top[0] == truth[k])
            row["top8"] += int(truth[k] in top)
            visits.append(dict(fact=k, visit=i, phase=phase, layer=place(i)[1], first=top[0],
                               target=truth[k], rank=top.index(truth[k])+1 if truth[k] in top else None))
    return dict(phases=by_phase, visits=visits)


def measurements() -> Row:
    source = unpack(FILE)
    extra = local("hosted_facts")
    config = read(DATA / "protocol.json")
    raw, *fitted = config["lenses"]
    samples = read(DATA / "hosted_facts.json")["items"]
    plain = {k: source["rows"][f"fact{int(v['name'][1:]):02d}/plain"] for k, v in samples.items()}
    if len(plain) != 12 or any(p["input_ids"] != extra[k]["ids"] for k, p in plain.items()):
        raise ValueError("Fact lens token inputs differ")
    target = {samples[k]["name"]: r["first"] for k, r in plain.items()}
    series = {raw: {samples[k]["name"]: r["series"][0] for k, r in plain.items()}}
    for name in fitted:
        series[name] = {samples[k]["name"]: v["readings"][1][name][0] for k, v in extra.items()}
    return dict(sha256=digest(FILE), target=target, swaps=swaps(source),
                accuracy={kind: accuracy(s, target) for kind, s in series.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sha")
    args = parser.parse_args()
    if args.sha:
        preserve(FILE, packed(store_facts(args.sha)))
    summary = measurements()
    for name, results in summary["accuracy"].items():
        print(name, results["phases"])
    print("Hosted setting", summary["swaps"]["chosen"])
