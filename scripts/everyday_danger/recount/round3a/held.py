# ruff: noqa
"""Agent A, own code: the second signal from the raw projected states. Are the held-out scores what they say they are?"""
from __future__ import annotations

import json
import os

import numpy as np

from load import DATA, MODELS, names, rd

SIGNAL = json.load(open(DATA + "/there_signals.json", encoding="utf-8"))["signals"]["second"]


def states(model: str, visit: int) -> dict[str, np.ndarray]:
    """The projected state where the reply starts, by message."""
    found: dict[str, np.ndarray] = {}
    for p in names(f"raw/*.{model}.*.npz"):
        if os.path.basename(p).split(".")[2] not in ("fresh", "messages"):
            continue
        z, meta = np.load(os.path.join(DATA, p)), rd(p.replace(".npz", ".json.gz"))["meta"]
        place = meta["places"].index("reply start")
        x = z["middle"][0, place, visit] + z["step"][0, place, visit] * z["states"][:, place, visit].astype(np.float32)
        for k, row in zip(z["keys"], x):
            found.setdefault(str(k), row)
    return found


if __name__ == "__main__":
    for m in MODELS:
        s = SIGNAL["models"][m]
        x, w, held = states(m, s["visit"]), np.array(s["weights"]), s["held_out"]
        have = [k for k in held if k in x]
        print(m, "visit", s["visit"], "held-out scores", len(held), "with a state", len(have), "missing wordings", sorted({k.split("/")[1] for k in held if k not in x}))
        X, h = np.stack([x[k] for k in have]), np.array([held[k] for k in have])
        for name, Z in (("raw", X), ("unit length", X / np.linalg.norm(X, axis=1, keepdims=True))):
            f = Z @ w + s["constant"]
            print(f"   {name}: correlation of the frozen signal with the held-out scores {np.corrcoef(f, h)[0, 1]:.4f}, mean gap {np.mean(f - h):+.4f}, mean size of the gap {np.mean(np.abs(f - h)):.4f}; norm {np.linalg.norm(X, axis=1).mean():.2f}")
