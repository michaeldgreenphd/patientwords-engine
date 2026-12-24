"""Exploratory CPU helpers built on the worked-examples model, lens and copy hooks."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from scripts.wording_examples.inside import copier
from scripts.wording_examples.lens import Lens
from scripts.wording_examples.models import Model

from . import DATA, Row, digest, read

Hooks = dict[int, Callable[[Any], Any]]


def load_lens(model: Model) -> Lens:
    """Check published bytes before loading on CPU. Only the final block is identity."""
    import torch
    from huggingface_hub import hf_hub_download

    pin = read(DATA / "pins.json")["lenses"][model.name]
    path = Path(hf_hub_download(pin["repo"], pin["name"], revision=pin["revision"], token=False))
    if path.stat().st_size != pin["size"] or digest(path) != pin["sha256"]:
        raise ValueError("Lens failed size or digest validation")
    lens = Lens(model, torch.load(path, map_location="cpu", weights_only=True))
    lens.info.update(pin)
    width = model.net.lm_head.weight.shape[1]
    if sorted(lens.maps) != list(range(len(model.layers) - 1)):
        raise ValueError(f"Unexpected lens coverage: {lens.info}")
    for i, matrix in lens.maps.items():
        if matrix.shape != (width, width) or not torch.isfinite(matrix).all() or matrix.norm() == 0:
            raise ValueError(f"Bad Jacobian at block {i}")
    return lens


def vectors(lens: Lens, layer: int, ids: list[int]) -> Any:
    """Pull back unembedding rows, with the same orientation as the lens read."""
    v = lens.net.lm_head.weight[ids].float() @ lens.maps[layer]
    if not v.isfinite().all() or (v.norm(dim=1) == 0).any():
        raise ValueError("Invalid direction")
    return v


def basis(rows: Any) -> Any:
    """Orthonormal columns for the row span. Repeated token directions need no extra basis vectors."""
    import torch

    _, s, vh = torch.linalg.svd(rows.double(), full_matrices=False)
    rank = int((s > s.max() * max(rows.shape) * torch.finfo(s.dtype).eps).sum())
    return vh[:rank].T.contiguous()


def project_out(x: Any, q: Any) -> Any:
    return x - (x @ q) @ q.T


def noise(seed: int, key: str, layer: int, count: int, width: int) -> Any:
    """Each draw is a direction shared across positions at this layer. Never touch the global RNG."""
    import torch

    b = hashlib.sha256(f"{seed}/{key}/{layer}".encode()).digest()
    generator = torch.Generator().manual_seed(int.from_bytes(b[:8], "big"))
    return torch.randn((count, width), generator=generator, dtype=torch.float64)


def matched(directions: Any, delta: Any) -> Any:
    """Shape (draws, positions, width). Preserve the step norm separately at every position."""
    length = directions.norm(dim=-1, keepdim=True)
    if (length == 0).any():
        raise ValueError("No remaining control direction")
    return (directions / length)[:, None, :] * delta.norm(dim=-1, keepdim=True)


def forward(model: Model, ids: Any, edits: Hooks, batch: int = 1) -> Any:
    """Validate hook multiplicity on every call including the copy controls."""
    with model.edits(edits) as called:
        result = model.net(input_ids=ids.expand(batch, -1), use_cache=False, logits_to_keep=1)
    if called != sorted(edits):
        raise RuntimeError(f"Unexpected hook calls {called}")
    lp = result.logits[:, -1].float().log_softmax(-1)
    if not lp.isfinite().all():
        raise ValueError("Non-finite next-token distribution")
    return lp


def self_check(model: Model, run: Row, layers: list[int], places: list[int]) -> float:
    """Whole-state copy into the same positions must reproduce the complete distribution."""
    pairs = [(p, p) for p in places]
    edits = {i: copier(run["states"][i], pairs) for i in layers}
    copied = forward(model, run["ids"], edits)[0]
    error = float((copied - run["logp"]).abs().max())
    if not error <= 1e-5:
        # Diagnose the failed check only. Never accept a failed copy using a new baseline.
        repeat = forward(model, run["ids"], {})[0]
        drift = float((repeat - run["logp"]).abs().max())
        difference = float((copied - repeat).abs().max())
        raise ValueError(f"Self-copy changed log probabilities by {error} at {places}. "
                         f"Clean repeat drift {drift}, copy vs repeat {difference}")
    return error


def best(model: Model, lp: Any) -> Row:
    index = int(lp.argmax())
    return dict(id=index, word=model.piece(index), p=float(lp[index].exp()))


def checked_token(model: Model, word: str) -> int:
    ids = model.tokenizer(word, add_special_tokens=False)["input_ids"]
    if len(ids) != 1 or model.piece(ids[0]) != word:
        raise ValueError(f"Expected one exact token for {word!r}, got {ids}")
    return ids[0]
