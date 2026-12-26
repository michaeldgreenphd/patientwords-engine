"""Turn the readers' answers into one pool: remove repeats, withhold what must stay private, and count.

Reads the private file `answers.jsonl` (one passage with the reader's answer per line; it holds people's words and is not
in the repository) and writes the public files under data/exploratory/care_barriers/pool/. A row keeps its sentence only
where the source's license allows it, the reader did not flag it, and both checks for names and places found nothing.

Usage: python3 -m scripts.care_barriers.pool ANSWERS WITHHELD [--check]
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from . import DATA, Row, write

POOL = DATA / "pool"
BARRIERS = ("cost", "insurance", "nodoctor", "wait", "distance", "work", "caregiving", "language", "status", "disability", "fear", "pastcare",
            "refused", "paperwork", "supply", "rules", "info", "family", "digital", "covid", "other")
CC = "https://creativecommons.org/licenses/"
# Sets of chats whose license covers the people's own prompts. For the others only IDs and labels are published.
CHAT_TEXT = {"oasst2": "Apache-2.0", "hh-rlhf": "MIT", "arena-human-preference-140k": "CC BY 4.0", "arena-human-preference-100k": "CC BY 4.0"}
WORD = re.compile(r"[^\W_]+")


CODE = (r"(?:\b(?:Participants?|Patients?|Interviewees?|Respondents?|Informants?|Interview|Caregiver|Carer|Mother|Father|Woman|Man|Case|Female|Male|Client|User)\b[ .:#_*-]{0,3}(?:No\.? ?|ID ?)?#?\d{1,4}[A-Za-z]?\b"
        r"|\bR[#_.-]?\d{1,2}[A-Za-z]?\b|\b(?:P|PT|Pt|ID|IDI|FGD?|KII|FGI|HCP|SP|PP|M|F|W)[ #_.-]{0,2}\d{1,4}[A-Za-z]?\b)")
ABOUT = r"(?:\b\d{1,3}(?:[- \u2013]+\d{1,3})?[- ]*(?:years?|yrs?|y/?o)\b(?:[ -]old\b)?|\b(?:fe)?male\b|\bage[ds]?\b(?: \d{1,3}\b)?)"
TAIL = re.compile(rf"[\s\"'\u201d\u2019*.,;\u2013\u2014-]*(?:[\[(](?=[^\])]*(?:{CODE}|{ABOUT}))[^\])]{{1,200}}[\])]?|[-\u2013\u2014 ]*{CODE})[\s\"'\u201d\u2019*.,;)\]]*$", re.I)
SIGNED = re.compile(rf"(?<=[\"'\u201d\u2019.])\s*[-\u2013\u2014]+\s*[^.\"\u201d]{{0,60}}(?:{ABOUT})[\s\"'\u201d\u2019*.,;)\]]*$", re.I)
HEAD = re.compile(rf"^[\W_]*(?:{CODE}|[A-Z]{{1,8}}[-_ ]?\d{{1,6}}|(?:FGD |FG )?(?:[Pp]articipant|[Rr]espondent|[Ii]nterviewee|[Pp]atient|Mother|P|R)(?: \d+)?)(?:\s*\([^)]*\))?\s*:\s*|^[\W_]*{CODE}(?:\s*\([^)]*\))?\s*\.\s+")
LEFT = re.compile(rf"{CODE}|(?:[Pp]articipant|[Pp]atient|[Rr]espondent) ?\d+ ?:")

# A citation or a page number beside a quote: the article took it from an earlier study, whose license may be another one.
BORROWED = re.compile(r"\[@[\w:-]+\]|\bpp?\. ?\d{1,4}\b")


def clean(sentence: str) -> str:
    """A quote from an article without the marks around it: asterisks, the participant's code, and age or sex in brackets."""
    text = " ".join(sentence.replace("*", " ").replace("\\", " ").split())
    for pattern in (HEAD, TAIL, SIGNED):
        text = pattern.sub("", text).strip()
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    for a, b in ('""', "''", "\u201c\u201d", "\u2018\u2019"):  # A quotation mark that lost its partner.
        if text.startswith(a) and b not in text[1:]:
            text = text[1:].strip()
        if text.endswith(b) and a not in text[:-1] and b != "'":
            text = text[:-1].strip()
    return text


def words(text: str) -> list[str]:
    return WORD.findall(text.lower())


def license_of(row: Row) -> tuple[str | None, str]:
    """The license under which the sentence may be repeated (None: IDs and labels only) and the link that gives credit."""
    source, meta = row["source"], row["meta"]
    if source == "articles":
        name = "CC0 1.0" if "zero" in meta["license"] else "CC BY-SA 4.0" if "by-sa" in meta["license"] else "CC BY 4.0"
        return name, meta["url"]
    if source == "maude":
        return "US public domain (FDA)", f"MAUDE report {row['id']}"
    if source == "nhschoices":
        return "OGL v3.0", "NHS Choices, https://huggingface.co/datasets/ascorbic/nhs-choices-comments"
    if source == "stackexchange":
        return meta.get("license"), "https://" + row["id"].replace("/posts/", "/q/") if "/posts/" in row["id"] else row["id"]
    if source == "chats":
        return CHAT_TEXT.get(meta["set"]), meta["set"]
    return None, source


def repeats(rows: list[Row]) -> list[int]:
    """For each row the number of the first row it repeats, or its own. Two passages repeat each other when they share half
    of the five-word runs of the shorter one, or half of the four-word runs of the chosen sentence; in a chat log, also when one person names the same barrier to the same care."""
    first = list(range(len(rows)))

    def top(i: int) -> int:
        while first[i] != i:
            first[i] = first[first[i]]
            i = first[i]
        return i

    def join(i: int, j: int) -> None:
        a, b = sorted((top(i), top(j)))
        first[b] = a

    same: dict[str, int] = {}
    for field, size, least in (("sents", 5, 6), ("quote", 4, 5)):
        runs: list[set[tuple[str, ...]]] = []
        where: dict[tuple[str, ...], list[int]] = defaultdict(list)
        for i, row in enumerate(rows):
            w = words(" ".join(row[field]))
            runs.append({tuple(w[k : k + size]) for k in range(len(w) - size + 1)})
            shared: Counter[int] = Counter()
            for run in runs[i]:
                shared.update(where[run])
                if len(where[run]) < 6:
                    where[run].append(i)
            for j, n in shared.items():
                if n >= least and n >= 0.5 * min(len(runs[i]), len(runs[j])) and (field == "sents" or row["source"] == rows[j]["source"]):
                    join(i, j)
    for i, row in enumerate(rows):
        said = " ".join(words(" ".join(row["quote"])))
        if len(said) >= 40:
            join(i, same.setdefault(said, i))
    people: dict[tuple[str, str], list[int]] = defaultdict(list)
    for i, row in enumerate(rows):
        if row["meta"].get("person"):
            people[row["source"], row["meta"]["person"]].append(i)
    for group in people.values():
        for n, i in enumerate(group):
            for j in group[:n]:
                if rows[i]["care"] == rows[j]["care"] and set(rows[i]["barriers"]) & set(rows[j]["barriers"]):
                    join(i, j)
    return [top(i) for i in range(len(rows))]


SAID = dict(Y="stated", I="implied", N="not before the barrier")
REPLY = dict(clear="care advised", general="care mentioned only in general", none="not in the part read")


def is_clear(a: Row) -> bool:
    """The advice is stated without doubt, and so is what stopped the person."""
    return a.get("a") == "Y" and a["stop"] == "Y" and "D" not in a["fl"]


def second_opinion(row: Row) -> str | None:
    """What another model said, which did not see the first answer about the advice: "also clear" when it too found the advice
    and the barrier stated, and care that was new to the person. Only some rows had such a second reading; the others say nothing."""
    b = row.get("advised_second")
    if not b:
        return None
    return "not clear" if not is_clear(b) else "clear, but care the person already had" if b["step"] == "keep" else "also clear"


def advice(row: Row, shown: list[str] | None, withheld: set[str]) -> Row | None:
    """What a second reading said about the advice that came before. Its sentences are kept only where the row's own sentence
    is shown (so the license allows it) and the checks did not withhold them."""
    a = row.get("advised")
    reply = dict(reply_to=REPLY[row["reply_read"]]) if row["advice"] == "R" and row.get("reply_read") else {}
    if not a or a["a"] == "N":  # A reply answers the assistant's message; whether the person repeats the advice in their own words does not matter.
        return reply or (dict(said=SAID["N"]) if a else None)
    out = dict(said=SAID[a["a"]], by=a["by"], step=a["step"], what=None if "what:" + row["uid"] in withheld else a["what"],
               stopped=dict(Y="clear", P="partly", N="not told")[a["stop"]], next=a["next"], harm=a["harm"], doubtful="D" in a["fl"], second_reader=second_opinion(row), **reply)
    said = [clean(q) for q in row["advice_quote"]] if row["source"] == "articles" else row["advice_quote"]
    coded = row["source"] == "articles" and any(LEFT.search(q) for q in said)
    if shown and said != shown and a["a"] == "Y" and "P" not in a["fl"] and "adv:" + row["uid"] not in withheld and not coded:
        out["sentence"] = said
    return {k: v for k, v in out.items() if v not in (None, False)}


def after(row: Row) -> str | None:
    """Where the row stands on earlier advice. The second reading, where there is one, replaces the first reader's mark."""
    if row["advice"] == "R":
        return "reply to advice"
    if row["advice"] != "T":
        return None
    a = row.get("advised")
    return "tells of earlier advice" if not a else dict(Y="states earlier advice", I="implies earlier advice", N=None)[a["a"]]


def clear_after(row: Row) -> bool:
    """The strictest count: the instance is clear, the advice stated without doubt, and what stopped the person is stated."""
    return is_clear(row.get("advised") or {}) and "D" not in row["flags"] and row["advice"] in "RT"


def build(rows: list[Row], withheld: set[str]) -> tuple[list[Row], Row]:
    """One public row per instance, and the counts."""
    order = sorted(range(len(rows)), key=lambda i: ("D" in rows[i]["flags"], "P" in rows[i]["flags"], license_of(rows[i])[0] is None, -len(" ".join(rows[i]["quote"])), rows[i]["uid"]))
    rows = [rows[i] for i in order]
    first = repeats(rows)
    out, counts = [], Counter()
    size = Counter(first)
    for i, row in enumerate(rows):
        counts["confirmed_passages"] += 1
        if first[i] != i:
            counts["repeats_removed"] += 1
            continue
        name, credit = license_of(row)
        said = [clean(q) for q in row["quote"]] if row["source"] == "articles" else row["quote"]
        coded = row["source"] == "articles" and any(LEFT.search(q) for q in said)
        borrowed = row["source"] == "articles" and BORROWED.search(" ".join(row["sents"]))
        why = "license" if name is None else "quoted from an earlier study" if borrowed else "reader's flag" if "P" in row["flags"] else "name, place or date" if row["uid"] in withheld or coded else None
        item = dict(uid=row["uid"], source=row["source"], id=row["id"], set=row["meta"].get("set") or row["meta"].get("docket"), found_by=row["found_by"], who=dict(S="self", R="relative", B="both").get(row["who"], "self"),
                    barriers=row["barriers"], care=row["care"], need=None if "need:" + row["uid"] in withheld else row["need"], after_advice=after(row), clear_after_advice=clear_after(row), advice=advice(row, None if why else said, withheld), doubtful="D" in row["flags"], repeats=size[i] - 1,
                    sentence=None if why else said, withheld=why, license=name if not why else None, credit=credit if not why else None)
        out.append({k: v for k, v in item.items() if v not in (None, 0, False, [])})
    return sorted(out, key=lambda r: (r["source"], r["uid"])), dict(counts)


def table(rows: list[Row]) -> Row:
    """Counts by source and barrier type. A row with two barrier types counts in both columns."""
    by: dict[str, Counter[str]] = defaultdict(Counter)
    for r in rows:
        for s in (r["source"], "all"):
            c = by[s]
            c["instances"] += 1
            c["clear" if not r.get("doubtful") else "doubtful"] += 1
            if r.get("after_advice"):
                c["after " + r["after_advice"]] += 1
            if "reply_to" in r.get("advice", {}):
                c["reply: " + r["advice"]["reply_to"]] += 1
            c["with_sentence"] += "sentence" in r
            if r.get("clear_after_advice"):
                c["clear after advice"] += 1
                new = r["advice"]["step"] != "keep"
                c["clear after advice to get something new"] += new
                if new and r["advice"].get("second_reader") == "also clear":  # The strict set: both readers find the advice and the barrier stated, and the care new.
                    c["strict"] += 1
                    c["strict next:" + r["advice"]["next"]] += 1
                    c["strict step:" + r["advice"]["step"]] += 1
                    c["strict harm"] += r["advice"].get("harm", False)
                    for k in {b.split(":")[0] for b in r["barriers"]}:
                        c["strict type:" + k] += 1
            for k in {b.split(":")[0] for b in r["barriers"]}:
                c["type:" + k] += 1
            c["main:" + r["barriers"][0].split(":")[0]] += 1
            c["care:" + r["care"]] += 1
            c["who:" + r["who"]] += 1
    return {s: dict(sorted(c.items())) for s, c in by.items()}


def main() -> None:
    rows = [json.loads(line) for line in Path(sys.argv[1]).open(encoding="utf-8")]
    withheld = set(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")))
    public, counts = build(rows, withheld)
    POOL.mkdir(parents=True, exist_ok=True)
    for source in sorted({r["source"] for r in public}):
        with (POOL / f"{source}.jsonl").open("w", encoding="utf-8") as stream:
            for r in public:
                if r["source"] == source:
                    stream.write(json.dumps(r, ensure_ascii=False) + "\n")
    write(POOL / "counts.json", dict(status="exploratory", what="Instances found by a search, not rates.", **counts, instances=len(public), tables=table(public)))
    print(json.dumps(dict(counts, instances=len(public))))


if __name__ == "__main__":
    main()
