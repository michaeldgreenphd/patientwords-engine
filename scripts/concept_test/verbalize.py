"""Exploratory curiosity after all stages. Qwen term states and the matching NLA verbalizer."""

from __future__ import annotations

import gc
import hashlib
import struct
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from scripts.wording_examples.examples import term_span
from scripts.wording_examples.models import Model

from . import DATA, Row, digest, read
from .inputs import items, sentence
from .runtime import self_check

SPEC = DATA / "nla_protocol.json"
PIN = "7badfb8b9e0d03f7391bdc6cbb659633cf06a0523a3aaa824e1feb0f4ea59e2b"
PROMPT = "6764bbcf0c2d22c1b8ab9840e2a6387c8f62d4a5aa4ae3f2696af8eef7c07122"


def protocol() -> Row:
    if digest(SPEC) != PIN:
        raise ValueError("Changed exploratory verbalizer protocol")
    return read(SPEC)


def vector_hash(values: list[float]) -> str:
    """Raw float32, little endian, one term position."""
    return hashlib.sha256(struct.pack(f"<{len(values)}f", *values)).hexdigest()


def check_verbalizer(payload: Row) -> None:
    spec = protocol()
    record = payload["verbalizer"]
    ids, pos = record["prompt_ids"], record["location"]
    if (payload["job"]["model"] != spec["base"] or record["protocol_sha256"] != PIN
            or any(record[k] != spec[k] for k in ("repo", "revision", "decoding"))
            or ids[pos-1:pos+2] != spec["slot"]
            or hashlib.sha256(struct.pack(f"<{len(ids)}I", *ids)).hexdigest() != PROMPT):
        raise ValueError("Verbalizer or prompt mismatch")


def extract(job: Row, record: Row, spec: Row) -> list[Row]:
    """Return only CPU lists. No model or tensor escapes into the second loading step."""
    from .records import observations

    cases = items("examples")
    prior = {r["id"]: (path, r) for m, path, r in observations("edits", "examples") if m == spec["base"]}
    model = Model(job["model"])
    record["model"] = model.record()
    layer = spec["layer"]
    rows = []
    for key in job["items"]:
        uid, side = key.split("__")
        case = cases[uid]
        text = sentence(case, side)
        entry = case["sides"][side]
        ids = model.ids(text)
        span = term_span(model, entry["frame"], entry["term"], ids)
        path, old = prior[uid]
        before = old["before"][side]
        if text != before["text"] or span != before["span"] or ids[0].tolist() != before["token_ids"]:
            raise ValueError("Verbalizer input differs from Stage 1")
        states, lp = model.states(ids)
        position = span[-1]
        amount = self_check(model, dict(ids=ids, states=states, logp=lp), [layer], [position])
        vector = states[layer, position].float().tolist()
        if len(vector) != spec["width"] or int(lp.argmax()) != before["first"]["id"]:
            raise ValueError("Unexpected state width or native leader")
        rows.append(dict(id=key, stage1_source=f"{path}/before/{side}", sentence=text, term=entry["term"],
                         layer=layer, position=position, piece=model.piece(int(ids[0, position])),
                         vector=vector, sha256=vector_hash(vector), self_max_error=amount))
    return rows


def checkpoint(spec: Row) -> tuple[Any, Any, Row]:
    """Verify the public files before the pinned, safetensors-only repository loader."""
    import yaml
    from huggingface_hub import hf_hub_download

    from scripts.logits_eval import load_pinned

    paths = {}
    for name, expected in spec["files"].items():
        path = Path(hf_hub_download(spec["repo"], name, revision=spec["revision"], token=False))
        if path.stat().st_size != expected["bytes"] or digest(path) != expected["sha256"]:
            raise ValueError(f"Unexpected verbalizer file {name}")
        paths[name] = path
    meta = yaml.safe_load(paths["nla_meta.yaml"].read_bytes())
    if (meta["extraction"]["layer_index"] != spec["layer"] or meta["d_model"] != spec["width"]
            or meta["extraction"]["injection_scale"] != spec["scale"]):
        raise ValueError("Incompatible NLA metadata")
    tokenizer, net, _ = load_pinned(spec["repo"], spec["revision"])
    return tokenizer, net.float(), meta


def prompt(tokenizer: Any, meta: Row, slot: list[int]) -> tuple[Any, int]:
    """The AV receives the published constant prompt, with no sentence or case labels."""
    words = meta["tokens"]
    neighbors = [words[k] for k in ("injection_left_neighbor_id", "injection_token_id", "injection_right_neighbor_id")]
    text = meta["prompt_templates"]["av"].format(injection_char=words["injection_char"])
    shown = tokenizer.apply_chat_template([dict(role="user", content=text)], tokenize=False,
                                          add_generation_prompt=True, enable_thinking=False)
    ids = tokenizer(shown, return_tensors="pt")["input_ids"]
    positions = [i for i, token in enumerate(ids[0].tolist()) if token == slot[1]]
    if len(positions) != 1 or neighbors != slot or ids[0, positions[0]-1:positions[0]+2].tolist() != slot:
        raise ValueError("Unexpected verbalizer injection slot")
    return ids, positions[0]


def inject(embeddings: Any, location: int, vector: list[float], scale: float) -> Any:
    import torch

    point = torch.tensor(vector, dtype=torch.float32)
    norm = point.norm()
    if (not torch.isfinite(norm) or norm <= 1e-8 or len(vector) != embeddings.size(-1)
            or not 0 <= location < embeddings.size(1)):
        raise ValueError("Bad verbalizer input vector or site")
    result = embeddings.clone()
    result[0, location] = point / (norm / scale).clamp_min(1e-8)
    if abs(float(result[0, location].float().norm()) - scale) > 0.001:
        raise ValueError("Bad injection norm")
    return result


def samples(tokenizer: Any, outputs: list[list[int]], config: Row) -> list[Row]:
    if len(outputs) != config["num_return_sequences"]:
        raise ValueError("Wrong number of NLA samples")
    rows = []
    for j, sequence in enumerate(outputs, 1):
        stop = next((i for i, token in enumerate(sequence) if token in config["eos_token_id"]), None)
        if not 0 < len(sequence) <= config["max_new_tokens"] or (stop is None and len(sequence) != config["max_new_tokens"]):
            raise ValueError("Unexplained verbalizer stop")
        ids = sequence if stop is None else sequence[:stop+1]
        rows.append(dict(sample=j, token_ids=ids, ended=stop is not None,
                         text=tokenizer.decode(ids, skip_special_tokens=True)))
    return rows


def run(job: Row, record: Row) -> Iterator[Row]:
    import torch

    spec = protocol()
    rows = extract(job, record, spec)
    gc.collect()
    tokenizer, net, meta = checkpoint(spec)
    ids, location = prompt(tokenizer, meta, spec["slot"])
    embeddings = net.get_input_embeddings()(ids)
    record["verbalizer"] = dict(protocol_sha256=PIN, repo=spec["repo"], revision=spec["revision"],
                                prompt_ids=ids[0].tolist(), location=location, decoding=spec["decoding"])
    check_verbalizer(record)
    for row in rows:
        seed = spec["first_seed"] + spec["tasks"].index(row["id"])
        x = inject(embeddings, location, row["vector"], meta["extraction"]["injection_scale"])
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            output = net.generate(inputs_embeds=x, attention_mask=torch.ones_like(ids), **spec["decoding"])
        yield dict(row, seed=seed, samples=samples(tokenizer, output.tolist(), spec["decoding"]))
