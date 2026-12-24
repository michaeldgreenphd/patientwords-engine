"""Keep the JSON results of a run, compressed, by environment. Model states and link tables stay in the run's artifacts."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

from . import RAW


def main(source: Path) -> None:
    for path in sorted(source.rglob("*.json")):
        env = path.relative_to(source).parts[0].split("__")[0]
        value = json.loads(path.read_text(encoding="utf-8"))
        target = RAW / env / f"{path.stem}.json.gz"
        target.parent.mkdir(parents=True, exist_ok=True)
        # mtime=0, so that the same result gives the same bytes.
        target.write_bytes(gzip.compress(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0))
        print(target.relative_to(RAW), target.stat().st_size)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
