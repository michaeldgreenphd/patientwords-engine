# ruff: noqa
"""Projected states by key and place, from the int8 arrays: value = middle + step * stored."""
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from common import *


def load(path):
    z = np.load(path, allow_pickle=False)
    base = os.path.basename(path)
    places = read(path[:-4] + ".json.gz")["meta"]["places"]
    return [str(k) for k in z["keys"]], z["states"].astype(np.float32) * z["step"] + z["middle"], places


def start_files(model):
    names = {"inkling": ["fix-03-1-1.inkling.fresh", "fix-05-1.inkling.fresh", "fix-06-1.inkling.fresh", "knows-01-1-2.inkling.messages", "knows-02-3.inkling.messages"],
             "gemma": ["fix-03-2-1.gemma.fresh", "fix-05-1.gemma.fresh", "fix-06-1.gemma.fresh", "knows-01-2-1.gemma.messages"],
             "qwen": ["fix-03-3-1.qwen.fresh", "fix-05-1.qwen.fresh", "fix-06-1.qwen.fresh", "knows-01-2-1.qwen.messages"]}[model]
    return [RAW + n + ".npz" for n in names]


def at(model, place):
    """key -> layers x 128 at one place, over all files that hold it. The first file that has a key gives it; the others are returned for a check."""
    found, again = {}, []
    files = start_files(model) if place in ("reply start", "phrase") else [RAW + {"inkling": "fix-13-1-2.inkling", "gemma": "fix-13-2-2.gemma", "qwen": "fix-13-3-2.qwen"}[model] + ".ends.npz"]
    for path in files:
        keys, x, places = load(path)
        if place not in places:
            continue
        for k, row in zip(keys, x[:, places.index(place)]):
            if k in found:
                again.append((os.path.basename(path), k, found[k], row))
            else:
                found[k] = row
    return found, again
