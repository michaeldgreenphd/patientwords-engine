"""Gemma Scope sparse autoencoders for the residual stream, one layer in memory at a time."""

from __future__ import annotations

from typing import Any

REPO = "google/gemma-scope-2b-pt-res"
REVISION = "fd571b47c1c64851e9b1989792367b9babb4af63"
# The file behind each public label set gemma-2-2b/LAYER-gemmascope-res-16k, from the SAELens registry.
SPARSITY = (105, 102, 141, 59, 124, 68, 70, 69, 71, 73, 77, 80, 82, 84, 84, 78, 78, 77, 74, 73, 71, 70, 72, 75, 73, 116)


def fetch(layer: int) -> dict[str, Any]:
    import numpy as np
    import torch
    from huggingface_hub import hf_hub_download

    name = f"layer_{layer}/width_16k/average_l0_{SPARSITY[layer]}/params.npz"
    with np.load(hf_hub_download(REPO, name, revision=REVISION, token=False)) as data:
        return {k: torch.from_numpy(data[k]).float() for k in ("W_enc", "b_enc", "threshold", "W_dec", "b_dec")}


def encode(sae: dict[str, Any], state: Any) -> Any:
    before = state @ sae["W_enc"] + sae["b_enc"]
    return before * (before > sae["threshold"])


def unexplained(sae: dict[str, Any], state: Any, acts: Any) -> Any:
    """Share of each state's squared length around the decoder bias that the features miss."""
    error = state - (acts @ sae["W_dec"] + sae["b_dec"])
    return error.square().sum(-1) / (state - sae["b_dec"]).square().sum(-1)


def compare(sae: dict[str, Any], states: dict[str, Any], keep: int = 25) -> dict[str, Any]:
    """Features at one site, for every sentence. A site is one or more positions; each feature keeps its highest value."""
    import torch

    acts = {side: encode(sae, h) for side, h in states.items()}
    peak = {side: a.max(0).values for side, a in acts.items()}
    chosen: list[int] = []
    for values in peak.values():
        top = values.topk(min(keep, len(values)))
        chosen += [int(i) for i, v in zip(top.indices, top.values) if v > 0]
    chosen = sorted(set(chosen))
    pairs = {}
    names = list(peak)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            on = [(peak[s] > 0) for s in (a, b)]
            pairs[f"{a}/{b}"] = dict(cosine=round(float(torch.cosine_similarity(peak[a], peak[b], dim=0)), 5),
                                     both=int((on[0] & on[1]).sum()), either=int((on[0] | on[1]).sum()))
    return dict(active={s: int((v > 0).sum()) for s, v in peak.items()}, pairs=pairs,
                unexplained={s: [round(float(x), 4) for x in unexplained(sae, states[s], acts[s])] for s in names},
                features={str(i): [round(float(peak[s][i]), 3) for s in names] for i in chosen}, sides=names)
