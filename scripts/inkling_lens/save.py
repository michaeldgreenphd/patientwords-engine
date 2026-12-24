"""Copy the answers of a run into the repository, compressed."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

from . import RAW


def rows(text: str) -> dict[str, tuple[bool, str]]:
    """Each whole row by its id, with whether it holds an answer. A row that a stopped run cut short is left out."""
    out: dict[str, tuple[bool, str]] = {}
    # Not splitlines(): model output holds characters such as U+2028, which it would treat as line ends.
    for line in text.split("\n"):
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        good = row["status"] == 200
        if good or not out.get(row["id"], (False, ""))[0]:
            out[row["id"]] = (good, line)
    return out


def main(folder: Path) -> None:
    """Add this run's answers to what earlier runs saved. An error never replaces an answer."""
    RAW.mkdir(parents=True, exist_ok=True)
    for path in sorted(folder.glob("*.jsonl")):
        target = RAW / f"{path.name}.gz"
        kept = rows(gzip.decompress(target.read_bytes()).decode("utf-8")) if target.exists() else {}
        for name, row in rows(path.read_text(encoding="utf-8")).items():
            if row[0] or not kept.get(name, (False, ""))[0]:
                kept[name] = row
        target.write_bytes(gzip.compress("".join(line + "\n" for _, line in kept.values()).encode("utf-8"), mtime=0))
        print(path.name, len(kept), "answers")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
