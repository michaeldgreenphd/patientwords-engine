"""Next-word probabilities for a list of sentences, one at a time and without padding."""

from __future__ import annotations

import os
import time
from collections import defaultdict
from typing import Any

from . import DATA, Row, read
from .examples import word_ids
from .models import Model


def run(args: Row) -> Row:
    """Read each sentence, then report every group's leading words in all sentences of that group."""
    import torch

    bank = read(DATA / args["prompts"])["prompts"]
    if "part" in args:
        index, count = args["part"]
        groups = list(dict.fromkeys(p["group"] for p in bank))
        chosen = set(groups[index::count])
        bank = [p for p in bank if p["group"] in chosen]
    start = time.time()
    model = Model(args["model"], "bfloat16")
    print("loaded", model.record(), round(time.time() - start, 1), flush=True)
    stop = int(os.environ["STOP_AT"]) - 60
    out: Row = dict(records={}, stopped=False)
    for precision in args["precision"]:
        if precision == "float32":
            model.widen()
        rows: list[Row] = []
        kept: dict[str, dict[str, Any]] = defaultdict(dict)
        seen: dict[str, Any] = {}
        clock = time.time()
        with torch.inference_mode():
            for p in bank:
                if precision == "bfloat16" and not p.get("reference_bfloat16"):
                    continue
                if time.time() > stop:
                    out["stopped"] = True
                    break
                text = p["text"]
                if text not in seen:
                    ids = model.ids(text)
                    seen[text] = (ids[0].tolist(), model.logp(ids).half())
                tokens, logp = seen[text]
                logp = logp.float()
                kept[p["group"]][p["id"]] = logp
                rows.append(dict(id=p["id"], group=p["group"], text=text, tokens=len(tokens),
                                 pieces=[model.piece(i) for i in tokens], top=model.top(logp, args.get("top", 20))))
                if "watch" in p:
                    rows[-1]["watched"] = {w: round(float(logp[i].exp()), 6) for w, i in word_ids(model, p["watch"])[0].items()}
                if len(rows) % 50 == 0:
                    print(precision, len(rows), "of", len(bank), round(time.time() - clock, 1), "s", flush=True)
        by_id = {r["id"]: r for r in rows}
        for members in kept.values():
            words = sorted({i for key in members for i, _, _ in by_id[key]["top"][:5]})
            for key, logp in members.items():
                by_id[key]["shared"] = [[i, model.piece(i), round(float(logp[i].exp()), 6)] for i in words]
        out["records"][precision] = dict(**model.record(), seconds=round(time.time() - clock, 1),
                                         distinct=len(seen), rows=rows)
    return out
