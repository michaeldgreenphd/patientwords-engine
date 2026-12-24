"""Rebuild the paper's result files from a rerun and compare every value with the committed one.

    python -m scripts.version_check.compare PAPER_CHECKOUT WORK_DIR

PAPER_CHECKOUT holds commit e7c8ea90. Its own code reduces the reruns, so both sides use the same rules.
Without a rerun the committed raw files give the committed results back; that case, "stored", is checked first.
"""

from __future__ import annotations

import gzip
import json
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from . import DATA, RAW

FOLDER = "data/exploratory/wording_examples"
STEPS = (("summary",), ("repaired", "repairs-next"), ("controls", "read", "next-controls"))
RESULTS = ("results.json", "repairs.json", "controls.json")
QUIET = {"seconds", "source", "created_utc", "run", "versions"}  # differ between any two runs


def rerun(env: str) -> dict[str, Path]:
    """Files of one environment by the name that the paper's code reads."""
    return {p.name[:-3]: p for folder in (env, f"graphs-{env}") for p in sorted((RAW / folder).glob("*.json.gz")) if not p.name.startswith("environment-")}


def build(checkout: Path, target: Path, files: dict[str, Path]) -> list[str]:
    """Copy the paper's code and data, put the rerun files in place, and reduce them. Returns the files replaced."""
    if target.exists():
        raise SystemExit(f"{target} exists; name a new folder")
    for part in ("scripts", FOLDER, "data/simulated", "medlang_circuits"):
        if (checkout / part).exists():
            shutil.copytree(checkout / part, target / part)
    raw, used = target / FOLDER / "raw", []
    for name, path in files.items():
        if (raw / name).exists():
            (raw / name).write_bytes(gzip.decompress(path.read_bytes()))
            used.append(name)
    for step in STEPS:
        subprocess.run([sys.executable, "-m", f"scripts.wording_examples.{step[0]}", *step[1:]], cwd=target, check=True, stdout=subprocess.DEVNULL)
    return used


def leaves(value: Any, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Any]]:
    if isinstance(value, dict):
        for k, v in value.items():
            if k not in QUIET:
                yield from leaves(v, (*path, str(k)))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from leaves(v, (*path, str(i)))
    else:
        yield path, value


def number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def difference(old: Any, new: Any) -> dict[str, Any]:
    a, b = dict(leaves(old)), dict(leaves(new))
    moved = sorted(((abs(a[k] - b[k]), k) for k in a.keys() & b.keys() if number(a[k]) and number(b[k]) and a[k] != b[k]), reverse=True)
    other = [k for k in a.keys() & b.keys() if a[k] != b[k] and not (number(a[k]) and number(b[k]))]
    return dict(values=len(a), numbers_moved=len(moved), largest=[["/".join(k), a[k], b[k]] for _, k in moved[:12]],
                words_or_labels_changed=[["/".join(k), a[k], b[k]] for k in sorted(other)][:60], count_of_those=len(other),
                only_in_one=len(a.keys() ^ b.keys()))


def main(checkout: Path, work: Path) -> None:
    out: dict[str, Any] = dict(status="exploratory", paper_commit="e7c8ea90", environments={})
    for env in ("stored", "old", "new"):
        files = {} if env == "stored" else rerun(env)
        used = build(checkout, work / env, files)
        out["environments"][env] = dict(files_rerun=used, results={
            n: difference(*(json.loads((root / FOLDER / n).read_text(encoding="utf-8")) for root in (checkout, work / env))) for n in RESULTS})
        for n, d in out["environments"][env]["results"].items():
            print(env, n, d["values"], "values,", d["numbers_moved"], "numbers moved,", d["count_of_those"], "words or labels changed,", d["only_in_one"], "in one only", d["largest"][:2])
    (DATA / "comparison.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
