"""Exploratory study: does a stated barrier to care change the advice of Llama 3.3 70B?

Writes only under data/, docs/ and scripts/ in the folders named barrier_test. It reuses code of scripts/everyday_danger.
"""

from __future__ import annotations

from pathlib import Path

from scripts.everyday_danger import Row, read, write

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "exploratory" / "barrier_test"
RAW = DATA / "raw"
STATUS = DATA / "status"
REQUEST = DATA / "run_request.json"
BRANCH = "claude/barrier-test"
SEED = 20261224

__all__ = ["BRANCH", "DATA", "RAW", "REQUEST", "ROOT", "SEED", "STATUS", "Row", "read", "write"]
