"""Exploratory metadata lookup for the public catalogue. No weights or inference here."""

from __future__ import annotations

import re
from typing import Any

from .. import Row
from ..lessons.dictionary import REPOSITORY

# The same immutable release used in Plan E. The layer and file differ.
REVISION = "fd571b47c1c64851e9b1989792367b9babb4af63"
CATALOGUE = "fc9257bcac63c81dd55b6a5f4788970f90ec1fc8"
COUNTS = (22, 38, 71, 139, 294)
LAYER = 20


def nearest(counts: tuple[int, ...]) -> int:
    return min(counts, key=lambda k: (abs(k - 70), k))


FILENAME = f"layer_{LAYER}/width_16k/average_l0_{nearest(COUNTS)}/params.npz"


def identify(info: Any) -> Row:
    """Require the same choices as the catalogue before pinning the selected file."""
    if (info.id != REPOSITORY or info.sha != REVISION or info.private is not False
            or info.gated not in (None, False)):
        raise ValueError("Wrong dictionary release")
    pattern = rf"layer_{LAYER}/width_16k/average_l0_([0-9]+)/params\.npz"
    counts = sorted(int(m[1]) for f in info.siblings if (m := re.fullmatch(pattern, f.rfilename)))
    if counts != list(COUNTS):
        raise ValueError("Different catalogue choices")
    selected, = [f for f in info.siblings if f.rfilename == FILENAME]
    if (not selected.lfs or not re.fullmatch("[0-9a-f]{64}", selected.lfs.sha256)
            or not 0 < selected.size <= 500 * 1024**2):
        raise ValueError("Missing file digest or unexpected size")
    return dict(catalogue=CATALOGUE, counts=counts, revision=REVISION, repository=REPOSITORY,
                file=FILENAME, size=selected.size, sha256=selected.lfs.sha256)


def lookup() -> Row:
    from huggingface_hub import HfApi

    return identify(HfApi(token=False).model_info(REPOSITORY, revision=REVISION, token=False,
                                                  files_metadata=True, timeout=20))
