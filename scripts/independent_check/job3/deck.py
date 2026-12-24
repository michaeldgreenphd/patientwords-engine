"""Every full reply of the lead and the Codex branch, without wording, model, condition or file name, in random order.

    python -I scripts/independent_check/job3/deck.py LEAD_CHECKOUT CODEX_CHECKOUT PRIVATE_FOLDER PUBLIC_FOLDER

PRIVATE_FOLDER gets deck.json (number and text) and key.json (number to every place where the text occurs). The key stays
there until the codes of the readers are committed. PUBLIC_FOLDER gets seal.json: the hashes of both files, so that a later
change of either would show. Texts that occur more than once are read once.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any, Iterator

SEED = 20261224
LEAD = "data/exploratory/wording_examples/raw"
CODEX = "data/exploratory/concept_test/raw"


def lead_replies(checkout: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    """Every reply in the lead branch's raw folder, with where it comes from."""
    for path in sorted((checkout / LEAD).glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict) or not isinstance(record.get("replies"), list):
            continue
        for row in record["replies"]:
            where = {k: row.get(k) for k in ("id", "repair", "layer", "strength") if row.get(k) is not None}
            for reply in row["replies"]:
                yield reply["text"], {"branch": "lead", "file": path.name, **where, "message": row.get("text"),
                                      "seed": reply.get("seed"), "tokens": reply.get("tokens"), "ended": reply.get("ended")}


def codex_replies(checkout: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    """Every reply in the Codex branch's raw folders, with where it comes from."""
    for path in sorted((checkout / CODEX).glob("*/*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        for row in record.get("rows") or [] if isinstance(record, dict) else []:
            for reply in row.get("replies") or []:
                yield reply["text"], {"branch": "codex", "file": f"{path.parent.name}/{path.name}", "id": row["id"], "arm": row["arm"],
                                      "message": row.get("prompt"), "seed": reply.get("seed"), "tokens": reply.get("tokens"), "ended": reply.get("ended")}


def main(lead: Path, codex: Path, private: Path, public: Path) -> None:
    places: dict[str, list[dict[str, Any]]] = {}
    for text, place in [*lead_replies(lead), *codex_replies(codex)]:
        places.setdefault(text, []).append(place)
    order = sorted(places)
    random.Random(SEED).shuffle(order)
    private.mkdir(parents=True, exist_ok=True)
    public.mkdir(parents=True, exist_ok=True)
    deck = json.dumps([[n, text] for n, text in enumerate(order, 1)], ensure_ascii=False, indent=0) + "\n"
    key = json.dumps({str(n): places[text] for n, text in enumerate(order, 1)}, ensure_ascii=False, indent=0) + "\n"
    (private / "deck.json").write_text(deck, encoding="utf-8")
    (private / "key.json").write_text(key, encoding="utf-8")
    counts = {branch: sum(p["branch"] == branch for v in places.values() for p in v) for branch in ("lead", "codex")}
    seal = {"status": "exploratory", "replies": counts, "distinct texts": len(order), "empty texts": sum(not t.strip() for t in order), "seed": SEED,
            "sha256": {"deck.json": hashlib.sha256(deck.encode()).hexdigest(), "key.json": hashlib.sha256(key.encode()).hexdigest()}}
    (public / "seal.json").write_text(json.dumps(seal, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(seal, indent=1))


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:5]))
