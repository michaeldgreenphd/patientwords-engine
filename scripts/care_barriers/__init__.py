"""Search public text for real people who say that something keeps them or a relative from getting care.

Exploratory (2026-12-26). See docs/exploratory/care_barriers/. The searches run on free GitHub-hosted runners. No text of
a person is printed, and candidates leave the runner only encrypted, in a draft release that is deleted after the study.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "exploratory" / "care_barriers"
REQUEST = DATA / "run_request.json"
CERTIFICATE = DATA / "certificate.pem"
BRANCH = "claude/project-thread-itfgw0"
Row = dict[str, Any]


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any, indent: int | None = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=indent, sort_keys=False) + "\n", encoding="utf-8")
