"""Look inside Gemma-2-2B with the same methods on every chosen example.

For each example the run reads the medical sentence, the everyday sentence and the
same sentence with an unrelated term. It records next words, two layer-by-layer
readouts, sparse features, activation patching and the similarity of states.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from . import Row, sae, write
from .examples import SIDES, UNRELATED_SENTENCE, Reader, aligned, load, sentence, term_span, word_ids
from .lens import Lens, fetch
from .models import Model

SITES = ("term_last", "term_whole", "after", "last")
# (source of the copied state, sentence that receives it)
COPIES = (("medical", "everyday"), ("everyday", "medical"), ("everyday", "everyday"),
          ("unrelated", "everyday"), ("sentence", "everyday"))


def site_pairs(site: str, source: Row, target: Row) -> list[tuple[int, int]]:
    """Which source position goes to which target position."""
    if site == "term_last":
        return [(source["span"][-1], target["span"][-1])]
    if site == "term_whole":
        return aligned(source["span"], target["span"])
    if site == "last":
        return [(source["length"] - 1, target["length"] - 1)]
    after = list(range(target["span"][-1] + 1, target["length"] - 1))
    return aligned(list(range(source["span"][-1] + 1, source["length"] - 1)), after)


def copier(source_state: Any, pairs: list[tuple[int, int]]) -> Any:
    def change(state: Any) -> Any:
        new = state.clone()
        for src, dst in pairs:
            new[:, dst] = source_state[src]
        return new

    return change


def patch(model: Model, reader: Reader, runs: dict[str, Row], layers: list[int]) -> Row:
    out: Row = {}
    for source, target in COPIES:
        table: Row = {}
        for site in SITES:
            pairs = site_pairs(site, runs[source], runs[target])
            rows = []
            for layer in layers:
                with model.edits({layer: copier(runs[source]["states"][layer], pairs)}) as calls:
                    logp = model.logp(runs[target]["ids"])
                if calls != [layer]:
                    raise RuntimeError("Expected one edit per forward pass")
                care, other = reader.sums(logp)
                rows.append([layer, round(care - other, 5), round(care, 5), round(other, 5), model.top(logp, 1)[0]])
                if source == target:
                    rows[-1].append(float((logp - runs[target]["logp"]).abs().max()))
            table[site] = dict(pairs=pairs, rows=rows)
        out[f"{source}>{target}"] = table
    return out


def readout(model: Model, lens: Lens, reader: Reader, runs: dict[str, Row], concept: dict[str, int]) -> Row:
    out: Row = {}
    for side in SIDES:
        run = runs[side]
        spots = [run["span"][-1], run["length"] - 1]
        for method in ("logit", "jacobian"):
            rows = []
            for layer in range(len(model.layers)):
                term, last = lens.read(run["states"][layer][spots], layer, method)
                order = term.argsort(descending=True).argsort()
                rows.append(dict(layer=layer, last=reader.summary(last), term=model.top(term, 8),
                                 concept={w: [int(order[i]) + 1, round(float(term[i]), 4)] for w, i in concept.items()}))
            out[f"{method}/{side}"] = rows
    return out


def similarity(runs: dict[str, Row]) -> Row:
    """Cosine between the states of two sentences, at the last term token and at the last token."""
    import torch

    out: Row = {}
    for a, b in (("medical", "everyday"), ("medical", "unrelated"), ("everyday", "unrelated")):
        for spot, index in (("term", lambda r: r["span"][-1]), ("last", lambda r: r["length"] - 1)):
            x, y = (runs[s]["states"][:, index(runs[s])] for s in (a, b))
            out[f"{a}/{b}/{spot}"] = [round(float(v), 5) for v in torch.cosine_similarity(x, y, dim=-1)]
    return out


def prepare(model: Model, example: Row) -> dict[str, Row]:
    runs: dict[str, Row] = {}
    for side in SIDES:
        ids = model.ids(sentence(example, side))
        states, logp = model.states(ids)
        runs[side] = dict(ids=ids, states=states, logp=logp, length=ids.shape[1],
                          span=term_span(model, example["frame"], example[side], ids))
    ids = model.ids(UNRELATED_SENTENCE)
    states, logp = model.states(ids)
    runs["sentence"] = dict(ids=ids, states=states, logp=logp, length=ids.shape[1], span=list(range(2, 8)))
    return runs


def measure(model: Model, lens: Lens, example: Row) -> tuple[Row, dict[str, Row]]:
    reader = Reader(model, example)
    concept, dropped = word_ids(model, example["concept"])
    runs = prepare(model, example)
    result = dict(
        id=example["id"], care=reader.care, other=reader.other, concept=concept, concept_not_one_token=dropped,
        next={s: dict(text=sentence(example, s), span=runs[s]["span"],
                      pieces=[model.piece(i) for i in runs[s]["ids"][0].tolist()],
                      **reader.summary(runs[s]["logp"], 20)) for s in SIDES},
        similarity=similarity(runs),
        readout=readout(model, lens, reader, runs, concept),
        patching=patch(model, reader, runs, list(range(len(model.layers)))),
    )
    return result, runs


def run(args: Row) -> Row | None:
    import numpy as np
    import torch

    output, stop = Path(args["output"]), int(os.environ["STOP_AT"]) - 60
    model = Model("gemma-2-2b", "float32")
    lens = Lens(model, fetch())
    print("loaded", model.record(), flush=True)
    kept: dict[str, dict[str, Row]] = {}
    results: dict[str, Row] = {}
    arrays: dict[str, Any] = {}
    slowest = 0.0
    with torch.inference_mode():
        for example in load(args["examples"], args.get("file")):
            clock = time.time()
            if results and clock + slowest > stop:
                print("no time left for", example["id"], flush=True)
                break
            result, runs = measure(model, lens, example)
            slowest = max(1.2 * (time.time() - clock), slowest)
            results[example["id"]] = result
            kept[example["id"]] = runs
            for side in SIDES:
                spots = [runs[side]["span"][-1], runs[side]["length"] - 1]
                arrays[f"{example['id']}/{side}"] = runs[side]["states"][:, spots].half().numpy()
            write(output / f"{args['label']}-{example['id']}.json",
                  dict(meta=args["meta"], model=model.record(), lens=lens.info, **result), indent=None)
            print(example["id"], round(time.time() - clock), "s", flush=True)
        np.savez_compressed(output / f"{args['label']}-states.npz", **arrays)
        features: dict[str, Row] = {name: {} for name in kept}
        for layer in range(len(model.layers) if args.get("features", True) else 0):
            if time.time() > stop - 30:
                print("no time left for features after layer", layer - 1, flush=True)
                break
            coder = sae.fetch(layer)
            for name, runs in kept.items():
                features[name][str(layer)] = {
                    "term": sae.compare(coder, {s: runs[s]["states"][layer][runs[s]["span"]] for s in SIDES}),
                    "last": sae.compare(coder, {s: runs[s]["states"][layer][-1:] for s in SIDES})}
            print("features", layer, flush=True)
    write(output / f"{args['label']}-features.json",
          dict(meta=args["meta"], source=dict(repo=sae.REPO, revision=sae.REVISION, sparsity=sae.SPARSITY),
               examples=features), indent=None)
    return dict(model=model.record(), finished=list(results), asked=args["examples"])
