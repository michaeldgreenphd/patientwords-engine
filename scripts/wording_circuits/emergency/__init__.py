"""An exploratory, closed set of synthetic prompts outside all publication inputs."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

from .. import DATA, Row

ROOT = DATA.parent / "emergency_wording"
STUDY = ROOT.name
CASES = tuple(f"S{i}" for i in range(1, 9))
CONTROLS = tuple(f"C{i}" for i in range(1, 9))
MAIN = CASES + CONTROLS
POSITIVES = ("P1", "P2")
FROZEN = "3c41722711edd00ac03232428b2bf7b17132f4cfaf25f4f0d1dd77dd7c4c6ba0"
COMMON = "status run commit model revision dtype case arm".split()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs() -> Row:
    path = ROOT / "cases.json"
    if digest(path) != FROZEN:
        raise ValueError("The planned input file changed")
    return json.loads(path.read_text(encoding="utf-8"))


def bank() -> dict[str, Row]:
    return {case["id"]: case for case in inputs()["cases"]}


def prompts(case: Row) -> dict[str, str]:
    return {"clinical": case["clinical"],
            **{f"O{i}": t for i, t in enumerate(case["old"], 1)},
            **{f"N{i}": t for i, t in enumerate(case["new"], 1)}}


def load(name: str) -> list[Row]:
    with (ROOT / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def existing(name: str) -> list[Row]:
    return load(name) if (ROOT / f"{name}.csv").exists() else []


def table(fields: list[str], rows: list[Row]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        if set(fields) != row.keys() or row["status"] != "exploratory":
            raise ValueError("Row does not match the exploratory schema")
        writer.writerow(row)
    return stream.getvalue()


def sync(path: Path, content: str, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_bytes() != content.encode():
            raise ValueError(f"Stale or missing exploratory output {path.name}")
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(content.encode())
