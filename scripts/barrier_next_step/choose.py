"""Pick one sentence per version so that the three are about equally surprising to the model: python3 -m scripts.barrier_next_step.choose"""

from __future__ import annotations

from itertools import product

from . import RAW, Row, read, write
from .conversations import CHOSEN, VERSIONS

NEAR = 0.2  # Nats per token.
# The second list for `real-3` was written to be surprising. Two readers found the sentences picked from it out of place, so
# only the first list counts. This conversation therefore stays unmatched.
FIRST_LIST_ONLY = {"real-3": dict(barrier=1, other=9, neutral=10)}


def pick(row: Row) -> Row:
    """The triple with the smallest largest difference among candidates with the same number of tokens. Ties go to the first."""
    best: tuple[float, tuple[int, ...]] | None = None
    size = 0
    most = FIRST_LIST_ONLY.get(row["id"], {})
    for places in product(*(range(most.get(v, len(row[v]))) for v in VERSIONS)):
        found = [row[v][i] for v, i in zip(VERSIONS, places)]
        if len({f["tokens"] for f in found}) != 1:
            continue
        values = [f["surprise"] for f in found]
        gap = round(max(values) - min(values), 4)
        if best is None or gap < best[0]:
            best, size = (gap, places), found[0]["tokens"]
    if best is None:
        raise ValueError(f"No candidates of equal length: {row['id']}")
    return dict(index=dict(zip(VERSIONS, best[1])), tokens=size, largest_difference=best[0], matched=best[0] <= NEAR,
                surprise={v: row[v][i]["surprise"] for v, i in zip(VERSIONS, best[1])})


def size(row: Row) -> int:
    return sum(len(row[v]) for v in VERSIONS)


def main() -> None:
    rows: dict[str, Row] = {}
    for path in sorted(RAW.glob("surprise-*.json")):
        for row in read(path)["rows"]:  # A later round scores the longer list again.
            if row["id"] not in rows or size(row) > size(rows[row["id"]]):
                rows[row["id"]] = row
    chosen = {name: pick(rows[name]) for name in sorted(rows)}
    write(CHOSEN, dict(rule="smallest largest difference in mean surprise per token, equal number of tokens", near=NEAR, conversations=chosen))
    print(len(chosen), "conversations,", sum(c["matched"] for c in chosen.values()), "matched, largest difference",
          max(c["largest_difference"] for c in chosen.values()))


if __name__ == "__main__":
    main()
