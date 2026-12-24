"""Deterministic, offline tables, result index and hashes for the exploratory study."""

from __future__ import annotations

import csv
import io
import json
import math
from collections.abc import Sequence
from pathlib import Path

from . import BANK, DATA, ROOT, WORKFLOW, Row, digest, encode, read
from .collect import hash_bytes, preserve

BUILD = "python -m scripts.loop_repair.report"
VERIFY = BUILD + " --verify"
MANIFEST = "SHA256SUMS"
PRODUCTS = {"results.json", "figure.json", *(f"stage{i}.csv" for i in range(5))}
SOURCE = ROOT / "scripts/loop_repair"


def text(value: object) -> str:
    """An empty field is unavailable. A measured zero, false or empty list stays explicit."""
    if value is None:
        return ""
    if isinstance(value, str):
        if "\0" in value:
            raise ValueError("Unexpected NUL")
        # Keep the raw strings as JSON literals for spreadsheet formula prefixes.
        if value.lstrip().startswith(("=", "+", "-", "@")) or not value.strip():
            return json.dumps(value, ensure_ascii=False)
        return value
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Non-finite number")
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def csv_bytes(stage: int, rows: Sequence[Row]) -> bytes:
    if not rows or stage not in range(5):
        raise ValueError("Missing stage")
    header = list(dict.fromkeys(k for row in rows for k in row))
    if "status" in header or "command" in header or "stage" in header:
        raise ValueError("Reserved headers")
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(["status", "stage", "command", *header])
    for row in rows:
        writer.writerow(["exploratory", stage, VERIFY, *(text(row.get(k)) for k in header)])
    return stream.getvalue().encode()


def inputs() -> dict[str, str]:
    """All study inputs and analysis code, without generated tables or mutable notes."""
    candidates = [WORKFLOW, SOURCE / "client.lock", *SOURCE.glob("*.py"), *DATA.rglob("*")]
    paths = [p for p in candidates if p.is_file() and p.name not in PRODUCTS | {MANIFEST}]
    from .bank import unpack
    records = unpack()["sources"]
    for name, value in records.items():
        path = BANK / name
        if digest(path) != value:
            raise ValueError(f"Input changed in the base bank: {name}")
        paths.append(path)
    # The secondary eligibility test also reads the original generation metadata.
    sources = read(DATA / "scope.json")["sources"]
    for name, value in sources.items():
        path = ROOT / name
        if digest(path) != value:
            raise ValueError(f"Changed contrast source: {name}")
        paths.append(path)
    paths.extend([ROOT / "data/exploratory/wording_circuits/cases.json", BANK / "examples.json"])
    return {str(p.relative_to(ROOT)): digest(p) for p in sorted(set(paths))}


def bundle(stages: list[tuple[Row, list[Row]]], figure: Row, provenance: Row) -> dict[str, bytes]:
    if len(stages) != 5 or figure.get("status") != "exploratory":
        raise ValueError("Expected all stages and one exploratory figure dataset")
    files = {"figure.json": encode(dict(figure, command=VERIFY))}
    blocks = {}
    for stage, (summary, rows) in enumerate(stages):
        name = f"stage{stage}.csv"
        files[name] = csv_bytes(stage, rows)
        blocks[f"stage{stage}"] = dict(table=name, records=len(rows), sha256=hash_bytes(files[name]),
                                       command=VERIFY, results=summary)
    index = dict(status="exploratory", schema=1, command=BUILD, verify=VERIFY, checksums=MANIFEST,
                 file_notes="UTF-8 CSV. Empty fields indicate unavailable or inapplicable measurements. "
                            "Lists, maps, booleans and formula-like strings are JSON. Indices are zero based. "
                            "Scores count pairs only after collapsing any indicated repeats.",
                 provenance=provenance, figure=dict(file="figure.json", sha256=hash_bytes(files["figure.json"])),
                 **blocks)
    files["results.json"] = encode(index)
    return files


def manifest(files: dict[str, bytes], sources: dict[str, str]) -> bytes:
    if set(files) != PRODUCTS:
        raise ValueError("Missing or extra output")
    generated = {str((DATA / n).relative_to(ROOT)): hash_bytes(raw) for n, raw in files.items()}
    if sources.keys() & generated.keys():
        raise ValueError("Ambiguous file")
    return "".join(f"{v}  {k}\n" for k, v in sorted((sources | generated).items())).encode()


def publish(files: dict[str, bytes], destination: Path, verify: bool) -> None:
    if set(files) != PRODUCTS | {MANIFEST}:
        raise ValueError("Incomplete artifact set")
    for name, payload in sorted(files.items()):
        target = destination / name
        if verify:
            if not target.is_file() or target.read_bytes() != payload:
                raise ValueError(f"Output differs: {name}")
        else:
            preserve(target, payload)
        print(name, len(payload), hash_bytes(payload))
