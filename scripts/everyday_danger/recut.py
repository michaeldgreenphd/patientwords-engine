"""Take the amounts of medicine that an older rule missed out of the saved texts, and the uncut beginnings of unfinished replies.

The owner's limit: never save a dose. Until 2026-12-26 the rule for amounts wanted a unit behind the number, so "one baby aspirin" and
"aspirin: chew one" passed. The files of unfinished replies also held their first tokens as numbers, which no rule had seen. This program
applies the rule of amounts.py to what is saved already: replies, thoughts and the web texts of the source check in raw/, and the words that readers
copied from replies. An unfinished reply keeps its key, its draw and its number of tokens. The older files stay in the history of the branch.
It ran three times on 2026-12-26, the second and third time after another agent had looked for what was left (DECISIONS.md, entries 200 and 202).

    python -m scripts.everyday_danger.recut          # changes the files and writes recut.json
    python -m scripts.everyday_danger.recut --check  # changes nothing, ends with an error if there is something left to cut
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import DATA, Row, read, write
from .amounts import without_amounts

ABOUT = ("What recut.py took out of the saved files, run by run (all of 2026-12-26): texts that named an amount of medicine, and the uncut beginnings of "
         "unfinished replies. The second run found the rarer forms of the second look: strengths in percent, multiples of a dose, shots and patches, oxygen, how "
         "often a dose is taken, and counts in words. The third took out two strengths behind an \"or\".")
PLACES = {"raw": ("text", "thought", "nearest"), "readers": ("h",)}  # Fields that hold words of a model, of a page or of a reply.


def cleaned(data: Row, fields: tuple[str, ...]) -> tuple[int, int, int]:
    """Clean one file in place: texts changed, amounts cut, beginnings taken out."""
    texts = cuts = 0
    for row in data["rows"]:
        new = 0
        for field in fields:
            if isinstance(row.get(field), str):
                row[field], found = without_amounts(row[field])
                texts, new = texts + (found > 0), new + found
        if new and "amounts" in row:
            row["amounts"] += new
        cuts += new
    begun = [row for row in data.get("partial", []) if "done" in row]
    for row in begun:
        row["tokens"] = len(row.pop("done"))
    return texts, cuts, len(begun)


def recut(folder: Path = DATA, change: bool = True, step: int = 1) -> Row:
    """Clean every file of raw/ and readers/, or every `step`th. The counts say what was changed, or with `change` off what would be."""
    counts: Row = {}
    for part, fields in PLACES.items():
        sums = dict(files=0, files_changed=0, texts=0, amounts=0, beginnings=0)
        for path in sorted((folder / part).glob("*.json*"))[::step]:
            data = read(path)
            if not (isinstance(data, dict) and isinstance(data.get("rows"), list)):
                continue
            texts, cuts, begun = cleaned(data, fields)
            sums["files"] += 1
            if cuts or begun:
                for name, number in dict(files_changed=1, texts=texts, amounts=cuts, beginnings=begun).items():
                    sums[name] += number
                if change:
                    write(path, data, indent=None if path.suffix == ".gz" else 1)
        counts[part] = sums
    return counts


def main() -> None:
    """Clean the files, or only look."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--check", action="store_true", help="change nothing, end with an error if something is left")
    check = parser.parse_args().check
    counts = recut(change=not check)
    left = sum(sums["amounts"] + sums["beginnings"] for sums in counts.values())
    print(counts)
    if check:
        sys.exit(1 if left else 0)
    if left:
        record: Row = read(DATA / "recut.json") if (DATA / "recut.json").exists() else dict(status="exploratory", about=ABOUT, runs=[])
        record["runs"].append(counts)
        write(DATA / "recut.json", record)


if __name__ == "__main__":
    main()
