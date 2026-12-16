"""Avoid redundant CPU weight copies in the exploratory TransformerLens 3.5.1 runs."""

from __future__ import annotations

import gc
import time
from collections.abc import Iterator
from typing import Any

from .. import Row
from . import bank
from .attribution import align


def matrices(model: Any) -> Iterator[Any]:
    """The pinned Unembed and GatedMLP both pass weight.T.contiguous() to F.linear."""
    yield model.unembed.W_U
    for layer in model.blocks:
        yield layer.mlp.W_in
        yield layer.mlp.W_gate
        yield layer.mlp.W_out


def reuse_transpose(weight: Any) -> int:
    """Give the original parameter a new stride but preserve every value, its type and its shape."""
    if weight.T.is_contiguous():
        return 0
    prepared = weight.T.contiguous().T
    if not prepared.equal(weight) or prepared.dtype != weight.dtype:
        raise ValueError("Weight values changed when packing")
    weight.set_(prepared)
    if not weight.T.is_contiguous():
        raise ValueError("Cannot reuse the contiguous transpose")
    return weight.numel() * weight.element_size()


def prepare(model: Any, stage: str, key: tuple[str, ...]) -> Row:
    """Require identical endpoint logits before using the more memory-efficient layout.

    During a backward pass autograd keeps the contiguous copies alive. Store
    each matrix once in the same layout that the unmodified library would
    otherwise copy on every pass. No matmul implementation or input changes.
    """
    import torch

    start = time.perf_counter()
    gc.collect()
    model.requires_grad_(False)
    with torch.no_grad():
        if stage == "clauses":
            prompt = model.to_tokens(bank()[key[0]]["clinical"])
        else:
            prompt = align(model, key[0], key[1])[0]
        before = model(prompt)
        size = sum(reuse_transpose(w) for w in matrices(model))
        after = model(prompt)
        if not before.equal(after):
            raise ValueError("The layout changed logits")
        seconds = time.perf_counter() - start
        print("Verified unchanged logits. Repacked bytes", size, "seconds", seconds, flush=True)
        return dict(prompt=list(key[:2]) if stage != "clauses" else [key[0], "clinical"],
                    bytes=size, identical_logits=True, seconds=seconds)
