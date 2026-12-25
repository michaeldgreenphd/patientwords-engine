"""Reuse exact hosted depth observations, then fill only missing sites and lenses."""

from __future__ import annotations

import json
from collections.abc import Iterable

from . import DATA, Row, digest, encode, read
from .bank import code, packed, unpack
from .clinical import readout_plan
from .collect import hash_bytes, preserve
from .landed import HOSTED, PLAIN, completion, inputs, rows, saved, split_answer
from .np_read import body, reduce
from .ordinary import local
from .reserve import from_git

SOURCE = HOSTED / "fit.json.gz"
PREVIOUS = HOSTED / "clinical.json.gz"
PLAN = DATA / "hosted_clinical.json"


def fit_controls(sha: str) -> Row:
    """Validate the additional ambiguous-word panel against its committed inputs."""
    design = from_git(sha, "fit_sentences.json")
    raw = from_git(sha, "raw/fit.jsonl.gz")
    prompts = json.loads(design)["sentences"]
    table = {f"{s['group']}/{n:02d}": s for n, s in enumerate(prompts, 1)}
    data: dict[str, Row] = {}
    for r in rows(raw):
        if r["status"] != 200:
            continue
        entry = table[r["id"]]
        p = entry["text"]
        request = body(dict(chat=False, text=p, types=read(DATA / "protocol.json")["lenses"]))
        if r["body"] != dict(request, numCompletionTokens=8):
            raise ValueError("Mismatched context control")
        position = p.index(read(DATA / "donors.json")["terms"]["fit"][1])
        if p.count(read(DATA / "donors.json")["terms"]["fit"][1]) != 1:
            raise ValueError("Ambiguous expression position")
        end = position + len(read(DATA / "donors.json")["terms"]["fit"][1])
        item = dict(text=p, span=[position, end], chat=False, types=request["type"])
        data[code(p)] = dict(id=r["id"], group=entry["group"], item=item, result=completion(r),
                             reading=reduce(item, r["answer"]))
    if len(data) != len(table) or {v["id"] for v in data.values()} != set(table):
        raise ValueError("Incomplete context panel")
    return dict(status="exploratory", sha=sha, design_sha256=hash_bytes(design), archive_sha256=hash_bytes(raw),
                rows=data)


def last_only(item: Row, record: Row) -> Row:
    """Keep the old prompt-end readout even where the term site was not archived."""
    reading = completion(record)
    if item["text"] != record["body"]["prompt"] or item["chat"]:
        raise ValueError("Prompt mismatch")
    _, _, last = split_answer(record["answer"])
    plain, = last["results"]
    return dict(ids=reading["input_ids"], name=plain["type"], values=[plain["top_tokens"], plain["top_probs"]])


def prior(queries: Row, parts: Iterable[str] = PLAIN) -> Row:
    archive: Row = {}
    full: Row = {}
    end: Row = {}
    if SOURCE.exists():
        fit = unpack(SOURCE)
        archive["fit"] = dict(sha=fit["sha"], sha256=fit["archive_sha256"])
        for k, v in fit["rows"].items():
            if k in queries and queries[k]["span"][1] == v["item"]["span"][1]:
                full[k] = dict(part="fit", source=v["id"], observation=v["reading"])
    for part in parts:
        if not (HOSTED / (part + ".json.gz")).is_file():
            raise ValueError(f"Unverified source {part}")
        cached = saved(part)
        relevant = (set(queries) & set(cached["rows"])) - set(full) - set(end)
        if not relevant:
            continue
        sha = cached["sha"]
        checksum, original = inputs(sha, part)
        if checksum != cached["archive_sha256"]:
            raise ValueError("Inconsistent archive")
        archive[part] = dict(sha=sha, sha256=checksum)
        for k in sorted(relevant):
            key = cached["rows"][k]["id"]
            record = original[key]
            item = queries[k]
            if part == "core":
                observed = reduce(item, record["answer"])
                full[k] = dict(part=part, source=key, observation=observed)
            else:
                end[k] = dict(part=part, source=key, observation=last_only(item, record))
    return dict(status="exploratory", archive=archive, full=full, end=end)


def prepare(cases: dict[str, Row]) -> None:
    plan = readout_plan(cases)
    kinds = read(DATA / "protocol.json")["lenses"]
    queries = {k: dict(v, types=kinds) for k, v in plan["items"].items()}
    cached = prior(queries)
    missing = {k: v for k, v in queries.items() if k not in cached["full"]}
    # A single public request returns all positions. Images of the last
    # position incidental to getting a missing phrase are checked separately.
    preserve(PREVIOUS, packed(cached))
    preserve(PLAN, encode(dict(status="exploratory", reused=digest(PREVIOUS), links=plan["links"], items=missing)))
    print(len(queries), "total", len(cached["full"]), "full reuse", len(cached["end"]), "old final-only")
    print(len(missing), "missing position or lens")


def same(old: list, new: list) -> Row:
    a, p = old
    b, q = new
    if any(len(x) != 48 for x in (a, b, p, q)):
        raise ValueError("Incomplete lists")
    return dict(same_first=sum(x[0] == y[0] for x, y in zip(a, b, strict=True)),
                identical=sum(x == y and s == t for x, y, s, t in zip(a, b, p, q, strict=True)),
                identical_last=a[-1] == b[-1] and p[-1] == q[-1])


def combine(plan: Row, prior_data: Row, observed: Row) -> Row:
    if set(plan["items"]) != set(observed) or set(observed) & set(prior_data["full"]):
        raise ValueError("Unplanned duplicate or missing readout")
    table = {k: dict(v["observation"], source=v["part"]+"/"+v["source"]) for k, v in prior_data["full"].items()}
    checks = {}
    for k, v in observed.items():
        result = dict(v, source=str(v["run"]))
        if k in prior_data["end"]:
            old = prior_data["end"][k]
            obs = old["observation"]
            name = obs["name"]
            if v["ids"] != obs["ids"]:
                raise ValueError("Inconsistent tokenization")
            phrase, end = result["readings"]
            checks[k] = same(obs["values"], end[name])
            result["readings"] = [phrase, dict(end, **{name: obs["values"]})]
            result["end_source"] = old["part"]+"/"+old["source"]
        table[k] = result
    if set(table) != {r["key"] for r in plan["links"]}:
        raise ValueError("Missing link to readouts")
    return dict(table=table, incidental_checks=checks)


def combined() -> Row:
    plan = read(PLAN)
    if plan["reused"] != digest(PREVIOUS):
        raise ValueError("Inconsistent origin")
    return combine(plan, unpack(PREVIOUS), local(PLAN.stem) if plan["items"] else {})
