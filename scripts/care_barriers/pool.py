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
        why = "license" if name is None else "reader's flag" if "P" in row["flags"] else "name, place or date" if row["uid"] in withheld else None
        item = dict(uid=row["uid"], source=row["source"], id=row["id"], set=row["meta"].get("set") or row["meta"].get("docket"), found_by=row["found_by"], who=dict(S="self", R="relative", B="both").get(row["who"], "self"),
                    barriers=row["barriers"], care=row["care"], need=None if "need:" + row["uid"] in withheld else row["need"], after_advice=dict(R="reply to advice", T="tells of earlier advice").get(row["advice"]), doubtful="D" in row["flags"], repeats=size[i] - 1,
                    sentence=None if why else row["quote"], withheld=why, license=name if not why else None, credit=credit if not why else None)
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
            c["with_sentence"] += "sentence" in r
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
