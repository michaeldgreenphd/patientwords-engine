"""Exploratory J-lens edits. Isolated from all study collectors and publication paths."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scripts.wording_examples import ROOT, Row, read, write

__all__ = ["DATA", "ROOT", "Row", "digest", "read", "write"]
DATA = ROOT / "data/exploratory/concept_test"
REQUEST = DATA / "run_request.json"
LEDGER = DATA / "minutes.csv"
LOCK = DATA / "calibrated.json"
BRANCH = "astra/chil-concept-test"
REPO = "michaeldgreenphd/patientwords-engine"
CHAT = "gemma-2-2b-it"
MODELS = ("gemma-2-2b", CHAT, "qwen3-1.7b")


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def historical_reply_report(path: Path, expected: str) -> bool:
    """Verify the original report inside a later one with extra top-level groups.

    This is reading context only. No experiment or score uses the old aggregate counts.
    Require the original keys, values, order and bytes through the final pinned field.
    """
    keys = ("status", "rules", "terms", "replies", "replies_agreement", "repaired", "repaired_agreement",
            "review", "review_agreement")
    expanded = read(path)
    if not isinstance(expanded, dict) or len(expanded) <= len(keys) or tuple(expanded)[:len(keys)] != keys:
        return False
    original = {k: expanded[k] for k in keys}
    body = (json.dumps(original, indent=1, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    return (hashlib.sha256(body).hexdigest() == expected
            and path.read_bytes().startswith(body.removesuffix(b"\n}\n") + b",\n"))


def historical_examples(path: Path, expected: str) -> bool:
    """Allow additional citations only if the entire pinned input can be recovered exactly."""
    # Lengths of each sources array, in file order at 06f95312. The digest also fixes
    # every ID, question, list and reference in those prefixes, including their order.
    counts = (4, 2, 4, 4, 2, 2, 3, 2, 1, 1)
    document = read(path)
    rows = document.get("examples") if isinstance(document, dict) else None
    if not isinstance(rows, list) or len(rows) != len(counts):
        return False
    canonical = json.dumps(document, indent=1, ensure_ascii=False, allow_nan=False).encode("utf-8")
    if path.read_bytes() not in (canonical, canonical + b"\n"):
        return False
    added = False
    for row, n in zip(rows, counts, strict=True):
        references = row.get("sources") if isinstance(row, dict) else None
        if not isinstance(references, list) or len(references) < n:
            return False
        added |= len(references) > n
        row["sources"] = references[:n]
    body = json.dumps(document, indent=1, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return added and hashlib.sha256(body).hexdigest() == expected


def check_pins(*, offline: bool = False) -> None:
    """Requests require exact files. Offline checks may authenticate append-only context."""
    from scripts.wording_examples.models import SOURCES

    pins = read(DATA / "pins.json")
    if pins["models"] != {m: list(SOURCES[m]) for m in MODELS}:
        raise ValueError("Model pins differ from the approved public copies")
    for name, expected in pins["sha256"].items():
        path = ROOT / name
        if digest(path) == expected:
            continue
        extensions = {"data/exploratory/wording_examples/replied.json": historical_reply_report,
                      "data/exploratory/wording_examples/examples.json": historical_examples}
        if offline and name in extensions and extensions[name](path, expected):
            continue
        raise ValueError(f"Changed input {name}")
