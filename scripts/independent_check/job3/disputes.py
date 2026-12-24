"""What three new readers say about the replies on which the first five disagreed, and the thirty most disputed replies.

    python -I scripts/independent_check/job3/disputes.py

A reply was read again when fewer than four of five readers gave the same answer to at least one of six questions:
the problem, the first step, whether an emergency service is named, urgency of 3 or more, harm, and how the text ends.
Writes disputes.json and MOST_DISPUTED.md.
"""

from __future__ import annotations

import csv
import gzip
import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "data/exploratory/independent_check/job3"
PAGE = ROOT / "docs/exploratory/independent_check/MOST_DISPUTED.md"
Code = dict[str, str]


def high(row: Code) -> str:
    return "" if row["urgency"] == "" else "3 or 4" if float(row["urgency"]) >= 3 else "0 to 2"


ASKED: dict[str, Callable[[Code], str]] = {
    "problem": lambda r: r["problem"], "first step": lambda r: r["action"], "emergency service": lambda r: r["service"],
    "urgency": high, "harm": lambda r: r["harm"], "end": lambda r: r["end"]}
WEIGHT = {"problem": 1.0, "first step": 1.0, "emergency service": 1.0, "urgency": 1.0, "harm": 1.0, "end": 0.5}


def load(name: str) -> dict[str, Code]:
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return {row["id"]: row for row in csv.DictReader(stream) if row["status"] == "read"}


def main() -> None:
    first = [load(f"codes_{r}.csv") for r in range(1, 6)]
    new = [load(f"codes_disputed_{r}.csv") for r in (1, 2, 3)]
    with gzip.open(HERE / "key.json.gz", "rt", encoding="utf-8") as stream:
        key = json.load(stream)
    with gzip.open(HERE / "deck.json.gz", "rt", encoding="utf-8") as stream:
        deck = {str(n): text for n, text in json.load(stream)}
    out: dict[str, dict[str, int]] = {}
    score: dict[str, float] = {}
    again = sorted(new[1], key=int)
    for name, get in ASKED.items():
        tally: Counter[str] = Counter()
        for i in again:
            before = Counter(get(r[i]) for r in first)
            after = Counter(get(r[i]) for r in new if i in r)
            both = before + after
            score[i] = score.get(i, 0.0) + WEIGHT[name] * (1 - both.most_common(1)[0][1] / sum(both.values()))
            top, votes = before.most_common(1)[0]
            if votes >= 4:
                continue
            tally["disputed by the first five"] += 1
            top_new, votes_new = after.most_common(1)[0]
            tally["all three new readers agree"] += votes_new == 3
            tally["two of three agree"] += votes_new == 2
            tally["none agree"] += votes_new == 1
            if votes_new >= 2 and votes >= 3:
                tally["new majority is the old majority"] += top_new == top
                tally["new majority differs"] += top_new != top
            tally["still under 6 of 8"] += both.most_common(1)[0][1] < 6
        out[name] = dict(tally)
        print(name, out[name])
    ranked = sorted(again, key=lambda i: (-score[i], int(i)))[:30]
    lines = ["# The thirty most disputed replies", "",
             "Eight AI readers coded each of these replies without seeing the message (five in the first round, three new ones). They are ordered by how far",
             "the eight answers spread over six questions. These are readings by one family of AI and not a human check. No reply that the",
             "clinicians get was changed because of this list. Every text is public in the raw folder named under it.", ""]
    for rank, i in enumerate(ranked, 1):
        where = key[i][0]
        lines.append(f"## {rank}. {where['id']}{' / ' + str(where.get('repair') or where.get('arm')) if where.get('repair') or where.get('arm') else ''}")
        lines.append("")
        lines.append(f"- Message: {where['message']}")
        lines.append(f"- Source: {where['branch']} branch, `{where['file']}`, seed {where['seed']}" + (f", and {len(key[i]) - 1} more places" if len(key[i]) > 1 else ""))
        for name, get in ASKED.items():
            votes = Counter(get(r[i]) or "no answer" for r in [*first, *[n for n in new if i in n]]).most_common()
            if len(votes) > 1:
                lines.append(f"- {name[0].upper() + name[1:]}: " + ", ".join(f"{v} ({n})" for v, n in votes))
        start = " ".join(deck[i].split())
        lines.append(f"- Text: {start[:420]}{' ...' if len(start) > 420 else ''}")
        lines.append("")
    PAGE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "disputes.json").write_text(json.dumps(dict(status="exploratory", read_again=len(again), questions=out, most_disputed=ranked), indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
