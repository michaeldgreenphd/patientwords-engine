"""Exploratory J-lens edits. Isolated from all study collectors and publication paths."""

from __future__ import annotations

import hashlib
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


def check_pins() -> None:
    """Fail closed if a frozen input or model pin has drifted."""
    from scripts.wording_examples.models import SOURCES

    pins = read(DATA / "pins.json")
    if pins["models"] != {m: list(SOURCES[m]) for m in MODELS}:
        raise ValueError("Model pins differ from the approved public copies")
    for name, expected in pins["sha256"].items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"Changed input {name}")
