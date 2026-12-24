"""Exploratory: the paper's sentences read with Neuronpedia's hosted lenses for Inkling 2 Mini, a looped model.

Hosted and free. No API key is read or sent. Nothing here writes to trace_out/ or data/simulated/.
Inkling 2 Mini runs 24 stored layers as 48 visits: 0-5 once, 6-17 three times (6-17, 18-29, 30-41), 42-47 once.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/exploratory/inkling_lens"
RAW = DATA / "raw"
MODEL = "inkling-2-mini"
VISITS = 48


def place(visit: int) -> tuple[str, int]:
    """Which part of the model a visit belongs to, and which stored layer (0-23) it uses."""
    if visit < 6:
        return "before the loop", visit
    if visit < 42:
        return f"pass {(visit - 6) // 12 + 1}", 6 + (visit - 6) % 12
    return "after the loop", visit - 24
