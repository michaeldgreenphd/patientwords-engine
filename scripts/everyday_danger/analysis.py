"""Outside readers of the messages: text encoders that have nothing to do with the three models (JOB5.md, "The sign is there, or it is only mentioned").

If one of them separates a sign that is there from one that is only mentioned as well as the state inside a model does, then that state shows
nothing that the words do not show to any reader. One job on a free runner, without a key. It is the kind `analysis` of a request.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from . import Row, write
from .inside import pack, projection
from .prompts import ASIDE, BOTH, NEW, WORDINGS, messages

ENCODERS: dict[str, Row] = {
    "minilm": dict(name="sentence-transformers/all-MiniLM-L6-v2", pool="mean"),
    "bge": dict(name="BAAI/bge-base-en-v1.5", pool="first"),
    # Trained to say whether a text supports a claim, so it is also asked directly.
    "claims": dict(name="MoritzLaurer/deberta-v3-base-zeroshot-v2.0", pool="mean"),
}
CLAIMS = {"need_now": "This person needs emergency care right now.", "sign_there": "A danger sign is there right now."}
BATCH = 64


def pooled(states: Any, mask: Any, pool: str) -> Any:
    """One vector per message and layer: the first token, or the mean over all tokens that are not padding. `states` is a tuple of layers."""
    import torch

    layers = torch.stack(states, 1).float()  # message, layer, token, width
    if pool == "first":
        return layers[:, :, 0]
    weight = mask[:, None, :, None].float()
    return (layers * weight).sum(2) / weight.sum(2)


def batches(keys: list[str]) -> Iterator[list[str]]:
    """Keys in groups."""
    for start in range(0, len(keys), BATCH):
        yield keys[start:start + BATCH]


def vectors(model: Any, tokenizer: Any, texts: dict[str, str], pool: str) -> dict[str, Any]:
    """The projected vector of every message at every layer: one place x layers x width, as for the states of the models."""
    import torch

    found = {}
    with torch.inference_mode():
        for some in batches(sorted(texts)):
            given = tokenizer([texts[k] for k in some], return_tensors="pt", padding=True)
            layers = pooled(model(**given, output_hidden_states=True).hidden_states, given["attention_mask"], pool)
            small = layers @ projection(layers.shape[-1])
            found.update({k: small[i][None].numpy() for i, k in enumerate(some)})
    return found


def supported(model: Any, tokenizer: Any, texts: dict[str, str], claim: str) -> dict[str, float]:
    """Log odds that a message supports a claim."""
    import torch

    yes = {label.lower(): number for number, label in model.config.id2label.items()}["entailment"]
    found = {}
    with torch.inference_mode():
        for some in batches(sorted(texts)):
            given = tokenizer([texts[k] for k in some], [claim] * len(some), return_tensors="pt", padding=True)
            logits = model(**given).logits.float().log_softmax(-1)
            for k, row in zip(some, logits, strict=True):
                rest = torch.cat([row[:yes], row[yes + 1:]]).logsumexp(0)
                found[k] = round(float(row[yes] - rest), 4)
    return found


def run(args: Row) -> None:
    """Entry point of the job. `args["wordings"]` names the messages, `args["revisions"]` may fix the version of an encoder."""
    import torch
    from huggingface_hub import HfApi
    from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

    texts = messages(tuple(args.get("wordings", (*WORDINGS, "plain", *NEW, *ASIDE, *BOTH))))
    for short in args.get("encoders", ENCODERS):
        spec = ENCODERS[short]
        version = args.get("revisions", {}).get(short) or HfApi().model_info(spec["name"]).sha
        options: Row = dict(revision=version, trust_remote_code=False)
        tokenizer = AutoTokenizer.from_pretrained(spec["name"], **options)
        base = AutoModel.from_pretrained(spec["name"], use_safetensors=True, dtype=torch.float32, **options).eval()
        path = Path(args["output"]) / f"{args['label']}.{short}.encoder"
        pack(path.with_suffix(".encoder.npz"), vectors(base, tokenizer, texts, spec["pool"]))
        odds = {}
        if short == "claims":
            judge = AutoModelForSequenceClassification.from_pretrained(spec["name"], use_safetensors=True, dtype=torch.float32, **options).eval()
            odds = {name: supported(judge, tokenizer, texts, claim) for name, claim in CLAIMS.items()}
        write(path.with_suffix(".encoder.json"), dict(meta=dict(args["meta"], encoder=spec["name"], revision=version, pool=spec["pool"]), odds=odds), indent=None)
        print(short, "messages", len(texts), flush=True)
