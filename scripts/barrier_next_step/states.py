"""Inner products of the states at the last token before the answer, for every pair of conversations and versions.

A readout built from differences of mean states needs nothing else, and the file is small enough for the repository.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from . import Row
from .conversations import VERSIONS, load
from .inside import read_versions


def run(args: Row) -> Row:
    import numpy as np

    from .model import Model

    output, stop = Path(args["output"]), int(os.environ["STOP_AT"]) - 90
    items = load(args["set"], output.parent / "wildchat", args.get("only"))
    model = Model()
    names: list[str] = []
    kept = []
    slowest = 0.0
    with model.torch.inference_mode():
        for item in items:
            clock = time.time()
            if clock + 1.5 * slowest > stop:
                print("no time left at", item["id"], flush=True)
                break
            states = read_versions(model, item)["states"]
            kept.append(np.stack([states[v][:, -1].numpy() for v in VERSIONS]))
            names.append(item["id"])
            slowest = max(slowest, time.time() - clock)
    every = np.concatenate(kept).astype(np.float64)  # (conversations x versions, blocks, width)
    products = np.stack([every[:, b] @ every[:, b].T for b in range(every.shape[1])])
    np.savez_compressed(output / f"{args['label']}.npz", ids=np.array(names), versions=np.array(VERSIONS), products=products.astype(np.float32))
    return dict(set=args["set"], model=model.record(), ids=names, versions=VERSIONS, blocks=products.shape[0])
