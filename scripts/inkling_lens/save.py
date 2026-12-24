"""Copy the answers of a run into the repository, compressed."""

from __future__ import annotations

import gzip
import sys
from pathlib import Path

from . import RAW


def main(folder: Path) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for path in sorted(folder.glob("*.jsonl")):
        # Not splitlines(): model output holds characters such as U+2028, which it would treat as line ends.
        lines = [line for line in path.read_text(encoding="utf-8").split("\n") if line.endswith("}")]
        (RAW / f"{path.name}.gz").write_bytes(gzip.compress(("\n".join(lines) + "\n").encode("utf-8"), mtime=0))
        print(path.name, len(lines), "answers")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
