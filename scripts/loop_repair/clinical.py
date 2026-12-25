"""Exploratory construction of aligned donor sets from the frozen source and term lists."""

from __future__ import annotations

import re
from collections.abc import Iterable

from . import DATA, Row, digest, read
from .bank import SIDES, code
from .design import RULES, settings, writers
from .generate import chat
from .sweep import MAX_SETTINGS, batches

DONORS = DATA / "donors.json"


def donors() -> Row:
    d = read(DONORS)
    extra = read(DATA / "terms_supplement.json")
    if set(d["terms"]) & set(extra["terms"]):
        raise ValueError("Repeated controls")
    d["terms"].update(extra["terms"])
    d["groups"] = extra["groups"]
    return d


def anchors(bank: Row) -> list[str]:
    ids = {r["id"]: r["pair"] for r in bank["rows"] if r["panel"] == "person"}
    return [ids[n] for n in read(DONORS)["anchors"]]


def span(text: str, term: str) -> list[int]:
    """Exact single occurrence. Exclude any trailing punctuation from the edited position."""
    hits = list(re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text))
    if len(hits) != 1:
        raise ValueError("Expected one aligned expression")
    start, end = hits[0].span()
    while end > start and not text[end-1].isalnum():
        end -= 1
    if end <= start:
        raise ValueError("No word in span")
    return [start, end]


def substitute(pair: list[str], terms: list[str]) -> Row:
    if len(pair) != 2 or len(terms) != 4 or any("<|" in v for v in (*pair, *terms)):
        raise ValueError("Expected two prompts, four expressions and no special tokens")
    prompts = pair + [pair[0].replace(terms[0], t, 1) for t in terms[2:]]
    if len(set(prompts)) != 4:
        raise ValueError("Non-distinct control")
    return dict(prompts=prompts, spans=[span(t, x) for t, x in zip(prompts, terms, strict=True)])


def candidates(bank: Row, key: str, spec: Row) -> list[str]:
    item = bank["pairs"][key]
    raw = [bank["prompts"][item[s]] for s in SIDES]
    result = []
    for name, terms in spec["terms"].items():
        try:
            substitute(raw, terms)
            substitute(item["questions"], terms)
        except ValueError:
            continue
        result.append(name)
    return sorted(result, key=lambda n: -sum(len(x) for x in spec["terms"][n][:2]))


def scenario(bank: Row, key: str, manual: Row | None = None) -> Row:
    p = bank["pairs"][key]
    if not p["guide"]:
        raise ValueError("Missing action source")
    spec = donors()
    frame = read(DATA / "frames.json")
    config = read(DATA / "protocol.json")
    group = p["group"]
    meanings = config["groups"] | frame["extra_meanings"]
    lexicons = bank["lexicons"] | spec["cue_lists"]
    raw = [bank["prompts"][p[s]] for s in SIDES]
    turns = p["questions"]
    options = candidates(bank, key, spec)
    if manual is not None:
        term, terms = manual["term"], manual["terms"]
        meaning = manual["meanings"]
        lexicon = manual.get("lexicon") or p["lexicon"]
        words = manual["words"] if "words" in manual else lexicons[lexicon]
        name = manual["name"]
    elif options:
        term = options[0]
        terms = spec["terms"][term]
        info = meanings[spec["groups"].get(group, group)]
        first, alternate = info["meanings"]
        meaning = [first, spec["alternative"].get(term, alternate)]
        lexicon = p["lexicon"] or spec["use_list"][term]
        words = lexicons[lexicon]
        name = info["name"]
    else:
        raise ValueError(f"Needs explicit donor controls for {key}")
    details = dict(key=key, family=group, term=term, terms=terms, name=name, meanings=meaning,
                   lexicon=lexicon, rule=p["rule"], guide=p["guide"], extension=lexicon in spec["call_lists"])
    compared = substitute(raw, terms)
    qa = substitute(turns, terms)
    if manual:
        for name, arg in (("raw", compared), ("questions", qa)):
            if name in manual:
                controls = manual[name]
                for i in [2, 3]:
                    arg["prompts"][i] = controls[i-2]
                    arg["spans"][i] = span(controls[i-2], terms[i])
    return dict(details, raw=dict(compared, meanings=meaning, **words), questions=qa)


def wrap(case: Row) -> Row:
    """Shift both endpoints exactly by the raw user-message prefix."""
    prompts = []
    spans = []
    for text, region in zip(case["prompts"], case["spans"], strict=True):
        message = chat(text)
        poses = [message.index(text)+idx for idx in region]
        if message[slice(*poses)] != text[slice(*region)]:
            raise ValueError("Misaligned positions")
        prompts.append(message)
        spans.append(poses)
    return dict(case, prompts=prompts, spans=spans)


def readout_plan(cases: dict[str, Row]) -> Row:
    prompts: Row = {}
    links = []
    for k, case in cases.items():
        for task in ("raw", "questions"):
            item = case[task]
            for i, side in enumerate(SIDES):
                t = item["prompts"][i]
                wrapped = task == "questions"
                key = code(chat(t) if wrapped else t)
                entry = dict(text=t, chat=wrapped, span=item["spans"][i])
                earlier = prompts.setdefault(key, entry)
                if earlier["text"] != t or earlier["chat"] != wrapped or earlier["span"][1] != entry["span"][1]:
                    raise ValueError(f"Unequal right boundary on the same input {key}")
                links.append(dict(key=key, pair=k, task=task, side=side, span=entry["span"]))
    return dict(status="exploratory", items=prompts, links=links)


def sweep_plan(cases: dict[str, Row], layers: Iterable[int], size: int = MAX_SETTINGS) -> Row:
    """Matched control sets for every position, direction, recipient and pass subset."""
    if type(size) is not int or not 1 <= size <= MAX_SETTINGS:
        raise ValueError("Invalid comparison group size")
    ordered = sorted(set(layers))
    if not ordered or not set(ordered) <= set(read(RULES)["layers"]):
        raise ValueError("Unknown comparison layers")
    parts = [settings("bank"), settings("flanks"), *[settings("middle", i) for i in ordered]]
    if 17 in ordered:
        if size % 4:
            raise ValueError("Require whole read/write groups")
        together = [s for bank in parts[0] for s in (bank, *writers(bank))]
        rest = [s for s in parts[-1] if s not in together]
        if set(together+rest) != set(parts[0]+parts[-1]) or len(set(together)) != len(together):
            raise ValueError("Missing or repeated middle comparison")
        parts[0], parts[-1] = together, rest
        if size >= len(parts[1]) + len(rest):
            # Non-bank settings can share all four unmodified inputs.
            parts[1].extend(parts.pop())
    groups = {}
    for k, case in sorted(cases.items()):
        for part in parts:
            for g, group in batches([(k, s) for s in part], size, contexts=1).items():
                for ext in ([False, True] if case["extension"] else [False]):
                    key = code("space " + g) if ext else g
                    if key in groups:
                        raise ValueError("Duplicate group")
                    groups[key] = dict(group, space=ext, original=g)
    return dict(status="exploratory", rules=digest(RULES), layers=ordered,
                cases={k: c["raw"] for k, c in cases.items()}, groups=groups)
