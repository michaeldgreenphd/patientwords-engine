"""Exploratory public dictionary loading and reconstruction at one fixed post-block site."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import Row

REPOSITORY = "google/gemma-scope-2b-pt-res"
FILENAME = "layer_6/width_16k/average_l0_70/params.npz"
LAYER = 6
WIDTH = 16384
SIZE = 2304
SHAPES = {"w_enc": (SIZE, WIDTH), "b_enc": (WIDTH,), "w_dec": (WIDTH, SIZE),
          "b_dec": (SIZE,), "threshold": (WIDTH,)}


def check_file(info: Any, filename: str = FILENAME) -> tuple[str, str]:
    """Only a public, ungated release with a declared digest can supply the dictionary."""
    if (info.id != REPOSITORY or info.private is not False or info.gated not in (None, False)
            or not re.fullmatch("[0-9a-f]{40}", info.sha)):
        raise ValueError("Public dictionary not available")
    item, = [f for f in info.siblings if f.rfilename == filename]
    if (not item.lfs or not re.fullmatch("[0-9a-f]{64}", item.lfs.sha256)
            or not 0 < item.size <= 500 * 1024**2):
        raise ValueError("Dictionary size or hash unavailable")
    return info.sha, item.lfs.sha256


@dataclass
class Dictionary:
    params: dict[str, Any]
    meta: Row

    def encode(self, vector: Any) -> Any:
        z = vector.float() @ self.params["w_enc"] + self.params["b_enc"]
        return z.clamp_min(0) * (z > self.params["threshold"])

    def rebuild(self, vector: Any) -> tuple[Any, Row]:
        codes = self.encode(vector)
        reconstructed = (codes @ self.params["w_dec"] + self.params["b_dec"]).to(vector.dtype)
        a, b = vector.double(), reconstructed.double()
        stats = dict(sse=(a - b).square().sum().item(),
                     cosine=((a @ b) / (a.norm() * b.norm())).item(), active=int((codes > 0).sum().item()))
        return reconstructed, stats


def fetch(previous: list[Row], stats: Row, *, filename: str = FILENAME) -> Dictionary:
    """Fetch only the selected arrays on the hosted worker. No model code or pickles."""
    import numpy as np
    import torch
    from huggingface_hub import HfApi, hf_hub_download

    pin = previous[0]["dictionary_revision"] if previous else None
    info = HfApi(token=False).model_info(REPOSITORY, revision=pin, token=False, files_metadata=True)
    revision, sha = check_file(info, filename)
    meta = dict(dictionary_revision=revision, dictionary_sha256=sha)
    if any(any(r[k] != v for k, v in meta.items()) for r in previous):
        raise ValueError("Dictionary changed")
    stats.update(dictionary=REPOSITORY, file=filename, **meta)
    path = Path(hf_hub_download(repo_id=REPOSITORY, filename=filename, revision=revision, token=False))
    with path.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != sha:
            raise ValueError("Dictionary digest mismatch")
    params = {}
    with np.load(path, allow_pickle=False) as arrays:
        for k in arrays.files:
            name = k.lower()
            if name == "scaling_factor" and np.all(arrays[k] == 1):
                continue
            if name not in SHAPES or name in params:
                raise ValueError("Unexpected dictionary entry")
            x = arrays[k]
            if x.shape != SHAPES[name] or x.dtype.kind != "f" or not np.isfinite(x).all():
                raise ValueError("Dictionary shape or precision mismatch")
            params[name] = torch.from_numpy(x).float()
    if params.keys() != SHAPES.keys():
        raise ValueError("Incomplete dictionary")
    print("Verified public dictionary", revision, sha, flush=True)
    return Dictionary(params, meta)
