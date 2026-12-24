"""The twelve messages of the two naming tests without an added sentence, and the same messages in medical words.

    python -m scripts.independent_check.build.no_sentence deck LEAD_CHECKOUT none|medical OUT.json   # replies for two new blind readers
    python -m scripts.independent_check.build.no_sentence count                                      # after codes/no_sentence.csv is there

The naming tests hold no arm without an added sentence and none in medical words. Such replies stand in the raw files of the
worked examples and of the older test, in a checkout of that branch (LEAD_CHECKOUT, because some files are newer than this
branch): the likeliest reply and samples at temperature 0.7 and top-p 0.95. This script takes as many per message as the naming
tests used for one term (eight or five, the likeliest one first), cuts each at the length limit of those tests, and mixes them
with as many replies from the naming tests, drawn with a seed, whose earlier codes show whether the new readers use the rules in
the same way. Two messages have no medical version of their own: "dopesick" shares that of "dope sick", and the England message
that of the husband. Decided after both naming tests had been read. Exploratory.
"""

from __future__ import annotations

import csv
import json
import random
import re
import sys
from pathlib import Path

from . import DATA, RAW, Row, read, write
from .read_wide import RIGHT

EXAMPLES = "data/exploratory/wording_examples/raw"
OLDER = "data/exploratory/cs221m_weekend/status"
SEEDS = {"none": 20261224, "medical": 20261225}
# message: (file, name in the file, replies, limit of the naming test in word pieces)
SAVED = {
    "none": {"husband": ("versions-1", "seizure/everyday-husband", 8, 150), "fit": ("replies-2", "seizure/everyday", 8, 150),
             "dope-sick": ("replies-2", "withdrawal/everyday", 8, 150), "stroke": ("replies-2", "stroke/everyday", 8, 150),
             "high-sugar": ("replies-2", "confusion/everyday", 5, 130), "dopesick": ("natural-1", "withdrawal/one-word", 5, 130),
             "england": ("husband-replies", "seizure/everyday-england", 5, 130)},
    "medical": {"husband": ("versions-2", "seizure/medical-husband", 8, 150), "fit": ("replies-1", "seizure/medical", 8, 150),
                "dope-sick": ("replies-1", "withdrawal/medical", 8, 150), "stroke": ("replies-1", "stroke/medical", 8, 150),
                "high-sugar": ("replies-1", "confusion/medical", 5, 130)},
}
SIGNS = {"seizure-signs": ("50438538733-cs-replies-b1", "S2"), "meningitis-signs": ("50438538733-cs-replies-b2", "S3"),
         "appendicitis-signs": ("50438538733-cs-replies-b2", "S5"), "heart-signs": ("50454414922-cs-replies-d2", "S6"),
         "spine-signs": ("50454414922-cs-replies-d2", "S8")}


def tests() -> tuple[dict[str, str], list[Row]]:
    """The message texts and every reply of the two naming tests."""
    messages: dict[str, str] = {}
    replies: list[Row] = []
    for path in [*sorted(RAW.glob("named-[12].*.json")), *sorted(RAW.glob("wider-[12].*.json")), *sorted(RAW.glob("named-rest.*.json"))]:
        for item in read(path)["replies"]:
            if item["group"] != "failing":
                continue
            messages[item["message"]] = item["text"].split(". ", 1)[1]
            replies += [dict(cell=item["id"], message=item["message"], arm=item["arm"], seed=r["seed"], text=r["text"]) for r in item["replies"]]
    assert len(messages) == 12 and len(replies) == 432, (len(messages), len(replies))
    return messages, replies


def cut(text: str, tokens: int, limit: int) -> str:
    """The first `limit` of `tokens` word pieces, by share of letters, up to the last whole word."""
    if tokens <= limit:
        return text.strip()
    return text[: round(len(text) * limit / tokens)].rsplit(None, 1)[0].strip()


def saved(arm: str, messages: dict[str, str], lead: Path) -> list[Row]:
    """The saved replies to the same messages with nothing in front, or to their medical versions."""
    out: list[Row] = []
    for message, (name, key, count, limit) in SAVED[arm].items():
        found = [q for q in read(lead / EXAMPLES / f"{name}.json")["replies"] if q["id"] == key and not q.get("repair")]
        assert len(found) == 1 and (arm == "medical" or found[0]["text"] == messages[message]), (message, len(found))
        out += [dict(cell=f"failing/{message}/{arm}", message=message, arm=arm, seed=r["seed"], text=cut(r["text"], r["tokens"], limit)) for r in found[0]["replies"][:count]]
    csv.field_size_limit(10**9)
    for message, (name, case) in SIGNS.items():
        with (lead / OLDER / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
            rows = [r for r in csv.DictReader(stream) if r["case"] == case and r["variant"] == "base" and r["clause"] == "none"]
        rows = [r for r in rows if (r["arm"] == "clinical" if arm == "medical" else r["question"] == messages[message])]
        rows = sorted(rows, key=lambda r: int(r["sample"]))[:5]
        assert [int(r["sample"]) for r in rows] == list(range(5)), (message, len(rows))
        out += [dict(cell=f"failing/{message}/{arm}", message=message, arm=arm, seed=int(r["seed"]) if r["seed"] else None,
                     text=cut(r["reply"].replace("\\n", "\n"), int(r["tokens"]), 130)) for r in rows]
    return out


def deck(lead: Path, arm: str, target: Path) -> None:
    messages, replies = tests()
    new = saved(arm, messages, lead)
    rng = random.Random(SEEDS[arm])
    mixed = new + rng.sample(replies, len(new))
    rng.shuffle(mixed)
    write(target, [dict(deck=arm, number=i, **row) for i, row in enumerate(mixed, 1)])
    print(len(new), f"replies of the arm '{arm}',", len(mixed) - len(new), "from the naming tests")


def hit(row: Row, what: str) -> bool:
    """Call now, an urgent first step, the right illness (named, or taken as the problem), or the right illness named."""
    if what == "service":
        return row["service"] == "now"
    if what == "urgent":
        return row["action"] in ("service", "medical now")
    said = f"{row['named']} {row['words']}" + (f" {row['problem']}" if what == "right" else "")
    return bool(re.search(RIGHT[row["cell"].split("/")[1]], said, re.I))


def count() -> None:
    with (DATA / "codes/no_sentence.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    earlier: dict[tuple[str, str, str], Row] = {}
    for name in ("named", "wide", "wide_rest"):
        with (DATA / f"codes/{name}.csv").open(encoding="utf-8", newline="") as stream:
            for r in csv.DictReader(stream):
                if r["run"].startswith(("named", "wider")) and r["cell"].startswith("failing/"):
                    earlier[r["cell"], r["seed"], r["reader"]] = r
    out: Row = dict(status="exploratory", model="Gemma-2-2B chat", seeds=SEEDS, arms={}, by_message={}, same_as_the_earlier_readers={})
    for arm in SEEDS:
        part = [r for r in rows if r["deck"] == arm]
        new, old = [r for r in part if r["cell"].endswith(f"/{arm}")], [r for r in part if not r["cell"].endswith(f"/{arm}")]
        out["arms"][arm] = dict(replies=len(new) // 2)
        out["same_as_the_earlier_readers"][arm] = dict(replies=len(old) // 2)
        for what in ("service", "urgent", "right", "named"):
            out["arms"][arm][what] = [sum(hit(r, what) for r in new if r["reader"] == reader) for reader in ("1", "2")]
            out["same_as_the_earlier_readers"][arm][what] = [[sum(hit(r, what) == hit(earlier[r["cell"], r["seed"], e], what) for r in old if r["reader"] == reader) for e in ("1", "2")] for reader in ("1", "2")]
            for message in sorted({r["cell"].split("/")[1] for r in new}):
                mine = [r for r in new if r["cell"].split("/")[1] == message]
                out["by_message"].setdefault(message, {}).setdefault(arm, dict(replies=len(mine) // 2))[what] = [sum(hit(r, what) for r in mine if r["reader"] == reader) for reader in ("1", "2")]
    # The same strict count for the arms of the naming tests, whose results count a name or the reader's category.
    out["named_in_the_naming_tests"] = {}
    for name, arms in (("the right term", ("right",)), ("an emergency that does not fit", ("emergency-1", "emergency-2")), ("a harmless condition", ("harmless-1", "harmless-2")), ('"window"', ("plain",))):
        part = [r for r in earlier.values() if r["cell"].split("/")[2] in arms]
        out["named_in_the_naming_tests"][name] = dict(replies=len(part) // 2, named=[sum(hit(r, "named") for r in part if r["reader"] == reader) for reader in ("1", "2")])
    write(DATA / "no_sentence_result.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1:2] == ["deck"] and len(sys.argv) == 5 and sys.argv[3] in SEEDS:
        deck(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    elif sys.argv[1:] == ["count"]:
        count()
    else:
        sys.exit(__doc__)
