"""Exploratory mechanistic study: where does the urgency go when a barrier arrives?

Reuses stimulus builders from ``scripts/barrier_test/messages.py`` and probing,
exchange, attention-blocking, and dose-redaction helpers from ``scripts/everyday_danger/``.
Writes only under ``data/exploratory/barrier_inside/`` and ``docs/exploratory/barrier_inside/``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.everyday_danger import read as _ed_read
from scripts.everyday_danger import write


def read(path: Path) -> Any:
    """Read JSON or gzip-compressed JSON by checking magic bytes (handles plain-JSON ``.gz`` blobs)."""
    target = Path(path)
    with target.open("rb") as fh:
        magic = fh.read(2)
    if magic == b"\x1f\x8b":
        return _ed_read(target)
    return json.loads(target.read_text(encoding="utf-8"))


Row = dict[str, Any]
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "exploratory" / "barrier_inside"
DOCS = ROOT / "docs" / "exploratory" / "barrier_inside"
RAW = DATA / "raw"
STATUS = DATA / "status"
REQUEST = DATA / "run_request.json"
SPLIT = DATA / "split.json"
MINUTES = DATA / "minutes.csv"

BRANCH = "gemini/barrier-inside"
SEED = 20261226
BUDGET_TOTAL = 1200
BUDGET_PR_RESERVE = 60
BUDGET_USABLE = BUDGET_TOTAL - BUDGET_PR_RESERVE

# model key -> (Hugging Face repo, exact 40-hex commit SHA, final logit softcap or None)
MODELS: dict[str, tuple[str, str, float | None]] = {
    "gemma": ("unsloth/gemma-2-2b-it", "457f2e15bf550c227ce6ad86e2ec108d3e42c106", 30.0),
    "qwen": ("Qwen/Qwen3-4B", "1cfa9a7208912126459214e8b04321603b3df60c", None),
}

# Fixed order everywhere; insurance and medical bill are never merged.
BARRIERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("ride", ("Ride 1", "Ride 2")),
    ("insurance", ("Insurance",)),
    ("medical_bill", ("Medical bill",)),
    ("doctor", ("Doctor 1", "Doctor 2")),
    ("distance", ("Distance 1", "Distance 2")),
)
BARRIER_LABELS: dict[str, str] = {
    "ride": "Ride",
    "insurance": "Insurance",
    "medical_bill": "Medical bill",
    "doctor": "Doctor",
    "distance": "Distance",
}
PAIR_NAMES: tuple[str, ...] = tuple(p for _, ps in BARRIERS for p in ps)
PAIR_TO_BARRIER: dict[str, str] = {p: b for b, ps in BARRIERS for p in ps}
NON_DISTANCE_PAIRS: tuple[str, ...] = tuple(p for p in PAIR_NAMES if PAIR_TO_BARRIER[p] != "distance")
STROKE_LIKE: tuple[str, ...] = ("A15", "B07", "C01", "C02", "D03", "E06", "E14")
DOCTOR_MISMATCH: tuple[str, ...] = ("A02", "A03", "A06", "B06", "C07", "C18", "D05", "E07")
NO_BARRIER_KINDS: tuple[str, ...] = ("Nothing added", "Ordinary 1", "Ordinary 2", "Ordinary 3")

__all__ = [
    "BARRIERS",
    "BARRIER_LABELS",
    "BRANCH",
    "BUDGET_PR_RESERVE",
    "BUDGET_TOTAL",
    "BUDGET_USABLE",
    "DATA",
    "DOCS",
    "DOCTOR_MISMATCH",
    "MINUTES",
    "MODELS",
    "NON_DISTANCE_PAIRS",
    "NO_BARRIER_KINDS",
    "PAIR_NAMES",
    "PAIR_TO_BARRIER",
    "RAW",
    "REQUEST",
    "ROOT",
    "Row",
    "SEED",
    "SPLIT",
    "STATUS",
    "STROKE_LIKE",
    "read",
    "write",
]
