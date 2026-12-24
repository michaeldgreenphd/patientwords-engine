"""Read-only exploratory check of previously scheduled hosted swaps. No NDIF intervention."""

from __future__ import annotations

import argparse
from collections import Counter

from . import Row
from .bank import code, packed, unpack
from .collect import preserve
from .landed import HOSTED, completion, inputs, saved
from .ordinary import measurements
from .screen import leading, membership

SAVE = HOSTED / "swaps.json.gz"


def verify(item: Row, expected: Row, plain: Row) -> Row:
    example, arm, lens, band = item["id"].split("/")
    task = item["body"]
    lo, hi = map(int, band.split("-"))
    source, = task["steerTokens"]
    target = task["swapToken"]
    if (code(task["prompt"]) != expected["everyday"] or source["type"] != lens or target["type"] != lens
            or task["steerLayers"] != list(range(lo, hi+1)) or task["temperature"] or item["status"] != 200):
        raise ValueError("Unexpected hosted contrast")
    edited = completion(item)
    if edited["input_ids"] != plain["input_ids"]:
        raise ValueError("Different hosted inputs")
    return dict(example=example, arm="intended" if arm == "condition" else "other",
                from_piece=source["token"], to_piece=target["token"], setting=lens + "/" + band,
                unedited=plain["id"], prompt=expected["everyday"], record=edited)


def extract(sha: str) -> Row:
    checksum, records = inputs(sha, "swaps")
    b, plain = unpack(), saved("core")["rows"]
    ids = {r["id"]: r["pair"] for r in b["rows"] if r["panel"] == "examples"}
    if len(records) != 72:
        raise ValueError("Incomplete swap panel")
    rows = []
    for k, item in sorted(records.items()):
        pair = ids[k.split("/")[0]]
        p = b["pairs"][pair]
        rows.append(dict(verify(item, p, plain[p["everyday"]]), pair=pair))
    return dict(status="exploratory", sha=sha, archive_sha256=checksum, rows=rows)


def changes(bank: Row, plain: Row, rows: list[Row], chosen: str | None) -> list[Row]:
    """Report all six settings. No log-odds claim when only eight entries were kept."""
    output = []
    for row in rows:
        k, pair = row["pair"], row["prompt"]
        info = bank["pairs"][k]
        lexicon = bank["lexicons"][info["lexicon"]]
        expected, base = [plain[info[side]] for side in ("medical", "everyday")]
        if info["everyday"] != pair or base["id"] != row["unedited"]:
            raise ValueError("Unmatched hosted original")
        words = [leading(r["text"]) for r in (expected, base, row["record"])]
        categories = [membership(w, lexicon) for w in words]
        a, b, c = categories
        lost = a == "care" and b != "care" if a and b else None
        switch = lost and c == "care" if c else None
        output.append(dict({n: v for n, v in row.items() if n != "record"},
                           selected=chosen == row["setting"], record_id=row["record"]["id"],
                           medical_word=words[0], original_word=words[1], changed_word=words[2],
                           medical_category=a, original_category=b, changed_category=c, lost=lost, restored=switch))
    return output


def table() -> tuple[Row, list[Row]]:
    chosen = measurements()["swaps"]["chosen"]
    data = unpack(SAVE)
    results = changes(unpack(), saved("core")["rows"], data["rows"], chosen)
    counts = Counter((r["setting"], r["arm"], r["pair"]) for r in results)
    if (len(counts) != 72 or set(counts.values()) != {1}
            or len({r["pair"] for r in results}) != 6 or len({r["setting"] for r in results}) != 6):
        raise ValueError("Incomplete or duplicated comparisons")
    tallies = {}
    for a in ("intended", "other"):
        subset = [r for r in results if r["selected"] and r["arm"] == a]
        tallies[a] = dict(n=len(subset), original_losses=sum(r["lost"] is True for r in subset),
                          restored=sum(r["restored"] is True for r in subset))
    return dict(sha=data["sha"], settings=6, selected=chosen, counts=tallies,
                control_note="Archival swaps lack matched self, unrelated and equal-size controls. "
                             "They cannot qualify as repairs or identify a carrier."), results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha")
    args = parser.parse_args()
    preserve(SAVE, packed(extract(args.sha)))
    print(table()[0])
