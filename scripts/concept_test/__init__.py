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


def check_pins(*, offline: bool = False) -> None:
    """Requests require exact files. Only offline checks allow an appended prior report."""
    from scripts.wording_examples.models import SOURCES

    pins = read(DATA / "pins.json")
    if pins["models"] != {m: list(SOURCES[m]) for m in MODELS}:
        raise ValueError("Model pins differ from the approved public copies")
    for name, expected in pins["sha256"].items():
        path = ROOT / name
        if digest(path) == expected:
            continue
        if offline and name == "data/exploratory/wording_examples/replied.json" and historical_reply_report(
                path, expected):
            continue
        raise ValueError(f"Changed input {name}")
