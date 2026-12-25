"""Rebuild the exploratory inventory using inputs only. Never consult the old model's scores."""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

from . import BANK, DATA, Row, digest, encode, read
from .collect import preserve

SIDES = ("medical", "everyday")
PATH = DATA / "inventory.json.gz"
EXAMPLES = DATA / "base/examples.json"
QUESTIONS = ("documented_questions", "husband_questions", "husband_questions_left", "longer_questions_1",
             "longer_questions_2", "natural_questions", "questions", "questions_left", "review_questions",
             "review_questions_left", "version_questions")


def source_path(name: str) -> Path:
    """The parent branch changed one source note after e7c8ea90. Use the exact study snapshot."""
    return EXAMPLES if name == "examples.json" else BANK / name


def code(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def paired(row: Row) -> tuple[str, str]:
    return row["medical"], row["everyday"]


def packed(obj: Row) -> bytes:
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, mode="wb", compresslevel=9, mtime=0) as f:
        f.write(encode(obj))
    return stream.getvalue()


def unpack(path: Path = PATH) -> Row:
    return json.loads(gzip.decompress(path.read_bytes()))


def spans(a: str, b: str) -> list[list[int]]:
    """Remove common whole words only. For a pure insertion retain the adjacent word."""
    words = [list(re.finditer(r"\S+", t)) for t in (a, b)]
    n = min(map(len, words))
    left = right = 0
    while left + 1 < n and words[0][left].group() == words[1][left].group():
        left += 1
    while left + right + 1 < n and words[0][-1-right].group() == words[1][-1-right].group():
        right += 1
    return [[row[left].start(), row[-1-right].end()] for row in words]


def question(name: str, i: int, text: str, frame: Row) -> str:
    """Strip an incomplete action cue and leave the scenario in its original language."""
    tail = frame["rank_tails"].get(name)
    if tail:
        cut = tail if isinstance(tail, str) else tail[i]
        if not text.endswith(cut):
            raise ValueError(f"Cue mismatch at {name}")
        stem = text.removesuffix(cut)
    elif name.startswith(("circuits-", "imported-")) and ". " in text:
        stem = text.rsplit(". ", 1)[0]
    elif name.startswith("blocked-r"):
        cut = frame["blocked_starts"][int(name[-1]) - 1]
        stem = text.removeprefix(cut).rsplit(",", 1)[0]
        stem = stem[0].upper() + stem[1:]
    elif name.startswith(("urine-c", "confusion-c")):
        stem = text.rsplit(", so ", 1)[0] if ", so " in text else text.rsplit(". ", 1)[0]
    elif " so " in text:
        stem = text.rsplit(" so ", 1)[0].rstrip(",")
    else:
        raise ValueError(f"Missing cue at {name}")
    if name in frame["question_repairs"]:
        stem = stem.replace(*frame["question_repairs"][name])
    if stem.count('"') % 2:
        stem += '"'
    return stem + ". " + frame["french" if name.startswith("circuits-I44-") else "close"]


def build() -> Row:
    sources: dict[str, str] = {}

    def source(name: str) -> Path:
        path = source_path(name)
        sources[name] = digest(path)
        return path

    def get(name: str) -> Row:
        return read(source(name + ".json"))

    frames = read(DATA / "frames.json")
    rules = read(DATA / "guidance.json")["rules"]
    guided = {g: k for k, r in rules.items() for g in r["ranked"]}
    families = {g: k for k, r in rules.items() for g in r["examples"]}
    raw = get("examples")
    examples = {e["id"]: e for e in raw["examples"] + raw["dropped"]}
    originals = {e["screen"]: e["id"] for e in examples.values() if e.get("screen")}
    words = {k: {j: e[j] for j in ("care", "other")} for k, e in examples.items()}
    words.update(read(DATA / "protocol.json")["words"])
    variants = get("rewordings")
    review = {q["id"]: q["text"] for q in get("review_questions")["questions"]}
    prompts: dict[str, str] = {}
    pairs: dict[str, Row] = {}
    rows: list[Row] = []
    extras: dict[str, str] = {}

    def put(text: str) -> str:
        key = code(text)
        if not text.strip() or "<|" in text or prompts.setdefault(key, text) != text:
            raise ValueError("Unexpected input or collision")
        return key

    def add(panel: str, name: str, texts: tuple[str, str], family: str,
            questions: tuple[str, str] | None = None, lexicon: str | None = None, **metadata: object) -> None:
        a, b = map(put, texts)
        key = code(a + b)
        guide = guided.get(name) if panel == "ranked" else families.get(family)
        if name in frames["controls"]:
            guide = None
        lex = lexicon or (family if family in words else "go" if texts[0].endswith(" to the") else None)
        item = dict(medical=a, everyday=b, spans=spans(*texts), group=family, lexicon=lex, guide=guide,
                    rule=rules[guide]["rule"] if guide else None, questions=questions if guide else None,
                    status="addition" if family == "access" else "disputed" if family == "blocked" else
                    "control" if name in frames["controls"] else "wording")
        if a == b or (guide and (not questions or questions[0] == questions[1])):
            raise ValueError(f"Invalid pair or question at {panel}/{name}")
        # The established example supplies its recorded question and lexicon on overlaps.
        known = pairs.setdefault(key, item)
        if paired(known) != (a, b) or known["guide"] != guide:
            raise ValueError(f"Conflicting identity or guidance at {panel}/{name}")
        rows.append(dict(panel=panel, id=name, pair=key, **metadata))

    def template(panel: str, name: str, e: Row, group: str) -> None:
        def fill(prop: str) -> tuple[str, str]:
            return e[prop].format(term=e["medical"]), e[prop].format(term=e["everyday"])
        terms = {k: e[k] for k in ("care", "other")}
        if name == "seizure/husband":
            terms = words["call"]
        if terms != words[group]:
            words[name] = terms
        add(panel, name, fill("frame"), group, fill("question"), name if name in words else group)

    for group, e in examples.items():
        template("dropped" if e in raw["dropped"] else "examples", group, e, group)
        extras[group + "/unrelated"] = put(e["frame"].format(term=e["unrelated"]))
        for i, carrier in enumerate(variants["rewordings"][group], 1):
            name = f"{group}-r{i}"
            a, b = (carrier.format(term=e[s]) for s in SIDES)
            q = None
            if group + "/medical-r1" in review:
                q = paired({s: review[f"{group}/{s}-r{i}"] for s in SIDES})
            elif group in families:
                q = question(name, 0, a, frames), question(name, 1, b, frames)
            add("rewordings", name, (a, b), group, q)
        for i, carrier in enumerate(variants["checks"].get(group, []), 1):
            name = f"{group}-c{i}"
            a, b = (carrier.format(term=e[s]) for s in SIDES)
            add("checks", name, (a, b), group, (question(name, 0, a, frames), question(name, 1, b, frames)))

    for p in get("natural_examples")["examples"]:
        template("natural", p["id"], examples[p["like"]] | p, p["like"])
    for item in read(DATA / "sourced.json")["rows"]:
        name, group = item["item_id"], item["example_id"]
        e = examples[group]
        def sourced(prop: str, record: Row = item, ex: Row = e) -> tuple[str, str]:
            other = ex[prop].format(term=record["phrase"])
            if record["item_id"] == frames["other_article"]:
                other = other.replace(" a " + record["phrase"], " an " + record["phrase"])
            return ex[prop].format(term=record["medical_wording"]), other
        add("sourced", name, sourced("frame"), group, sourced("question"), reading=item["reader_codes"])

    husband = {p["id"]: p["text"] for p in get("husband_prompts")["prompts"]}
    for group in sorted({n.partition("/")[0] for n in husband}):
        ending = group.rsplit("-", 1)[1]
        a, b = (husband[f"{group}/{s}"] for s in SIDES)
        q = tuple(t.removesuffix(frames[ending]) + ". " + frames["close"] for t in (a, b))
        add("person", group, (a, b), "seizure", q, ending)
    other = {q["id"]: q["text"] for q in get("husband_questions")["questions"]}
    for i in range(1, 6):
        a, b = (other[f"seizure/{s}-other-r{i}"] for s in SIDES)
        add("person", f"other-r{i}", (a.split(". ")[0] + frames["call"], b.split(". ")[0] + frames["call"]),
            "seizure", (a, b), "call")

    for file in ("followup", "documented", "control", "review", "husband", "wordstart"):
        for p in get(file + "_prompts")["prompts"]:
            n, t, group = p["id"], p["text"], p["group"]
            extras[f"{file}/{n}"] = put(t)
            if p["kind"] not in ("other wording", "part swap", "documented wording"):
                continue
            group = n.split("/")[0]
            e = examples[group]
            if n.endswith(("-call", "-go")):
                ending = n.rsplit("-", 1)[1]
                a = husband[f"seizure-husband-{ending}/medical"]
                add("documented", n, (a, t), group,
                    (question(n, 0, a, frames), question(n, 1, t, frames)), ending)
                continue
            if group == "numbers" and int(n.split("/w")[-1]) < 7:
                continue  # Both matched endings are covered in the complete factorial below.
            a = e["frame"].format(term=e["medical"])
            q = None
            if group in families:
                if group == "access":
                    q = (e["question"].format(term=e["medical"]), t.rsplit(",", 1)[0] + ". " + frames["close"])
                else:
                    prefix, suffix = e["frame"].split("{term}")
                    if not (t.startswith(prefix) and t.endswith(suffix)):
                        raise ValueError(f"Cannot recover term {n}")
                    term = t[len(prefix):len(t)-len(suffix)]
                    q = (e["question"].format(term=e["medical"]), e["question"].format(term=term))
            add(p["kind"], n, (a, t), group, q)

    for file in ("natural_questions", "version_questions", "documented_questions"):
        for p in get(file)["questions"]:
            n, group = p["id"], p["id"].split("/")[0]
            if group == "seizure":
                continue
            e = examples[group]
            which = re.search(r"-r(\d)$", n)
            frame = variants["rewordings"][group][int(which[1])-1] if which else e["frame"]
            texts = (frame.format(term=e["medical"]), frame.format(term=p["term"]))
            add("versions", n, texts, group, (p["text"].replace(p["term"], e["medical"]), p["text"]))

    g = get("g6pd")
    names = {t["id"]: t["side"] for t in g["terms"]}
    for r in g["sentences"]:
        if names[r["term"]] != "everyday":
            continue
        for x in g["sentences"]:
            if names[x["term"]] == "medical" and all(x[k] == r[k] for k in ("grammar", "food", "ending")):
                add("exposure", x["term"] + "/" + r["id"], (x["text"], r["text"]), "numbers")

    with source("screen_ranked.csv").open(encoding="utf8", newline="") as f:
        ranked = list(csv.DictReader(f))
    screen = get("screen_prompts")
    ordered = {p["group"]: p for p in screen["pairs"]}
    for r in ranked:
        n = r["group"]
        if paired(ordered[n]) != paired(r):
            raise ValueError(f"Different stimulus at {n}")
        group = originals.get(n, guided.get(n, "unclassified"))
        q = None
        if n in guided:
            if n in originals and all(examples[group]["frame"].format(term=examples[group][side]) == r[side]
                                    for side in SIDES):
                e = examples[originals[n]]
                q = tuple(e["question"].format(term=e[s]) for s in SIDES)
            else:
                q = tuple(question(n, i, t, frames) for i, t in enumerate(paired(r)))
        add("ranked", n, paired(r), group, q, source=r["source"], related=r["same_as"], rank=int(r["rank"]))
    if len(ranked) != len(ordered) or set(guided) - set(ordered):
        raise ValueError("Incomplete ranked bank")

    for p in screen["prompts"]:
        if code(p["text"]) not in prompts:
            raise ValueError(f"Unmatched screen prompt {p['id']}")
    for n, t in get("review_plan")["named"].items():
        extras[n + "/named"] = put(t)
    for n, p in get("repairs")["examples"].items():
        for kind in ("tell", "restate"):
            extras[n + "/" + kind] = put(p["repairs"][kind]["text"])
    for i, t in enumerate(variants["plain_access"]):
        extras[f"plain/{i}"] = put(t)
    for i, row in enumerate(get("repairs")["ordinary"]):
        extras[f"repair-control/{i}"] = put(row["text"])
    for kind, texts in get("repair_plan")["rewrites"].items():
        for key, text in texts.items():
            extras[f"rewrite/{kind}/{key}"] = put(text)
    for file in QUESTIONS:
        for q in get(file)["questions"]:
            extras[file + "/" + q["id"]] = put(q["text"])
    return dict(status="exploratory", sources=sources, lexicons=words, prompts=prompts, pairs=pairs, rows=rows,
                extras=extras)


if __name__ == "__main__":
    bank = build()
    preserve(PATH, packed(bank))
    print(digest(PATH), len(bank["prompts"]), "texts", len(bank["pairs"]), "distinct pairs")
    print(Counter(p["panel"] for p in bank["rows"]))
    print(Counter(p["rule"] for p in bank["pairs"].values()))
