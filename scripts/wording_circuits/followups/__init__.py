"""Exploratory follow-ups. Use the frozen prompts and leave both earlier studies intact."""

from __future__ import annotations

from .. import DATA, DOCS, Row
from ..emergency import CONTROLS
from ..lessons import read_rows, split, states

ROOT = DATA.parent / "cs221m_followups"
PAGES = DOCS / ROOT.name
TRAIN = tuple(split("train"))
TEST = tuple(split("test"))
CASES = ("D15", "I20", *TRAIN, *TEST, *CONTROLS)
SEEDS = tuple(range(20261218, 20261238))
Key = tuple[str, str]
TARGETS = tuple(states.keys("test", "case")) + tuple((c, a) for c in CONTROLS for a in ("clinical", "O1"))
VERSIONS = tuple((c, a) for c, a in TARGETS if c in TEST and a != "clinical")
REFERENCES = tuple((c, "clinical") for c in TEST)
BOTH = tuple(k for k in TARGETS if k[0] in CONTROLS)
LAYER = 17


def existing(stage: str) -> list[Row]:
    path = ROOT / f"{stage}.csv"
    return read_rows(path) if path.is_file() else []
