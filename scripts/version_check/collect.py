"""Keep the JSON results of a run, compressed, by environment. Model states and link tables stay in the run's artifacts."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

from . import RAW


def main(source: Path) -> None:
    for path in sorted(source.rglob("*.json")):
        env, _, job = path.relative_to(source).parts[0].partition("__")
        value = json.loads(path.read_text(encoding="utf-8"))
        # The patching lane gives every job the same file name; the other scripts name the file after the job.
        name = f"{path.stem}__{job}" if path.stem.startswith("batch_summary") else path.stem
        target = RAW / env / f"{name}.json.gz"
        target.parent.mkdir(parents=True, exist_ok=True)
        # mtime=0, so that the same result gives the same bytes.
        target.write_bytes(gzip.compress(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0))
        print(target.relative_to(RAW), target.stat().st_size)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
