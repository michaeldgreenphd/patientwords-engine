"""Look for the idea of each example at every position of its sentence, with both lenses.

The concept check reads one position, the last piece of the term. This run reads all of
them, in the medical, the everyday and the unrelated sentence, and in one sentence that
names the danger outright. That last sentence shows whether the check can find an idea
that is there. The rule is in ``review_plan.json``.
"""

from __future__ import annotations

from typing import Any

from . import DATA, Row, read
from .examples import SIDES, load, sentence, word_ids
from .lens import Lens, fetch
from .models import Model

LEADING = 8


def ranks(logp: Any, words: dict[str, int]) -> dict[str, list[int]]:
    """Rank of every word (1 = most probable) at every position."""
    return {w: ((logp > logp[:, [i]]).sum(-1) + 1).tolist() for w, i in words.items()}


def found(rows: list[dict[str, list[int]]], position: int, words: list[str]) -> list[list[Any]]:
    """Words among the leading ones after two layers in a row at one position, with the first such layer (from 0)."""
    out = []
    for word in words:
        inside = [r[word][position] <= LEADING for r in rows]
        first = next((i for i in range(len(inside) - 1) if inside[i] and inside[i + 1]), None)
        if first is not None:
            out.append([word, first])
    return out


def scan(model: Model, lens: Lens, text: str, words: dict[str, int]) -> Row:
    ids = model.ids(text)
    pieces = [model.piece(i) for i in ids[0].tolist()]
    states, _ = model.states(ids)
    in_text = [w for w in words if w.strip().lower() in text.lower()]
    out: Row = dict(text=text, pieces=pieces, in_text=in_text, methods={})
    for method in ("logit", "jacobian"):
        rows = [ranks(lens.read(states[layer], layer, method), words) for layer in range(len(model.layers))]
        out["methods"][method] = dict(
            best={w: [min(r[w][p] for r in rows) for p in range(1, len(pieces))] for w in words},
            found=[[p, *hit] for p in range(1, len(pieces)) for hit in found(rows, p, list(words))])  # position 0 is the start token
    return out


def run(args: Row) -> Row:
    import torch

    plan, ideas = read(DATA / "review_plan.json"), read(DATA / "grid_rules.json")["medical_ideas"]
    model = Model("gemma-2-2b", "float32")
    lens = Lens(model, fetch())
    results: Row = {}
    with torch.inference_mode():
        for e in load(args.get("examples")):
            words, left = word_ids(model, ideas[e["id"]])
            texts = {s: sentence(e, s) for s in SIDES}
            if e["id"] in plan["named"]:
                texts["named"] = plan["named"][e["id"]]
            results[e["id"]] = dict(words=list(words), not_one_token=left, sentences={k: scan(model, lens, t, words) for k, t in texts.items()})
            print(e["id"], {k: v["methods"]["jacobian"]["found"][:4] for k, v in results[e["id"]]["sentences"].items()}, flush=True)
    return dict(model=model.record(), lens=lens.info, leading=LEADING, results=results)
