"""Read a middle layer as if it were the last one: the logit lens and the Jacobian lens.

The logit lens applies the model's own final norm and word table to a middle
state. The Jacobian lens first multiplies the state by the average effect that
the layer has on the last layer, estimated once on ordinary text by its authors.
"""

from __future__ import annotations

import hashlib
from typing import Any

FILE = dict(repo="neuronpedia/jacobian-lens", revision="725c0b375bb3b5a8b3a2883744c59ab34bd7145a",
            name="gemma-2-2b/jlens/Salesforce-wikitext/gemma-2-2b_jacobian_lens.pt",
            sha256="837219484bdcce54495bccb34b45cf1a48f41044bdb3eac59028c2d20d8c8d64")


def fetch() -> Any:
    import torch
    from huggingface_hub import hf_hub_download

    path = hf_hub_download(FILE["repo"], FILE["name"], revision=FILE["revision"], token=False)
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        while block := stream.read(1 << 24):
            digest.update(block)
    if digest.hexdigest() != FILE["sha256"]:
        raise ValueError("The Jacobian lens file has changed")
    return torch.load(path, map_location="cpu", weights_only=True)


class Lens:
    def __init__(self, model: Any, data: Any) -> None:
        self.net = model.net
        self.maps = {int(k): v.float() for k, v in data["J"].items()}
        self.count = len(model.layers)
        self.info = dict(FILE, prompts=int(data.get("n_prompts", 0)), layers=sorted(self.maps))
        self.cap = getattr(self.net.config, "final_logit_softcapping", None)

    def unembed(self, state: Any) -> Any:
        logits = self.net.lm_head(self.net.model.norm(state))
        if self.cap:
            logits = self.cap * (logits / self.cap).tanh()
        return logits.float().log_softmax(-1)

    def read(self, state: Any, layer: int, method: str) -> Any:
        """Log probabilities for states of shape (positions, width) taken after the layer."""
        if method == "jacobian" and layer != self.count - 1:
            if layer not in self.maps:
                raise KeyError(f"No Jacobian for layer {layer}")
            state = state @ self.maps[layer].T
        return self.unembed(state)
