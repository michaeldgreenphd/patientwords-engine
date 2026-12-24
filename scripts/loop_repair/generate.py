"""Exploratory remote generation. Construct prompt IDs explicitly and audit their return."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from . import DATA, Row, read

END = "<|end_message|>"
REPLY = "<|message_model|><|content_text|>"
THINKING = "<|message_model|><|content_thinking|>"
PAD_ID = 199999
STOP_ID = 200006


def chat(text: str, think: bool = False) -> str:
    """One turn. Match the hosted non-thinking prefix, including the assistant header."""
    effort = "0.9" if think else "0"
    prompt = (f"<|message_system|><|content_text|>Thinking effort level: {effort}{END}"
              f"<|message_user|><|content_text|>{text}{END}")
    return prompt if think else prompt + REPLY


def pieces(tokenizer: Any, text: str) -> list[int]:
    ids = tokenizer.encode(text, add_special_tokens=False)
    if not ids or tokenizer.decode(ids, skip_special_tokens=False) != text:
        raise ValueError("Token roundtrip")
    return ids


def finish(tokenizer: Any, ids: list[int], think: bool = False) -> Row:
    """Only visible text. Never write scratch content from a thinking-on run."""
    stop = ids.index(STOP_ID) if STOP_ID in ids else len(ids)
    text = tokenizer.decode(ids[:stop], skip_special_tokens=False)
    headers = {}
    if think:
        # The template separates a thinking message from an answer with END.
        # A text marker embedded in an unfinished thinking message cannot
        # identify a visible answer. Retain only indicators and visible text.
        headers = dict(thinking_header=False, answer_header=False)
        messages, text = text.split(END), ""
        for message in messages:
            message = message.lstrip()
            if message.startswith(THINKING):
                headers["thinking_header"] = True
            if message.startswith(REPLY):
                headers["answer_header"] = True
                text = message.removeprefix(REPLY)
                break
    text = text.partition(END)[0].partition("<|")[0]
    return dict(text=text, tokens=stop, stopped=stop < len(ids), **headers)


def generated(model: Any, ids: list[list[int]], settings: Row) -> tuple:
    """Read the first distribution and generated IDs, no weights."""
    import torch

    seed = settings.pop("seed", None)
    with model.generate(ids, remote=True, **settings) as tracer:
        logits = model.output.logits[:, -1]
        if seed is not None:
            torch.manual_seed(seed)
        prob, token = logits.float().softmax(-1).topk(8)
        greedy = logits.argmax(-1).save()
        top_probs = prob.save()
        top_ids = token.save()
        sequences = tracer.result.save()
    return top_ids, top_probs, greedy, sequences


def parameters(sample: bool, limit: int, seed: int | None) -> Row:
    settings = dict(max_new_tokens=limit, do_sample=sample, pad_token_id=PAD_ID, eos_token_id=STOP_ID,
                    logits_to_keep=1)
    if sample:
        settings.update(temperature=0.7, top_p=0.95, top_k=0, seed=seed)
    return settings


def invoke(model: Any, ids: list[list[int]], sample: bool, limit: int,
           is_chat: bool = False, think: bool = False, generate: Callable = generated,
           seed: int | None = None) -> list[Row]:
    values = generate(model, ids, parameters(sample, limit, seed))
    return decode(model, ids, sample, limit, is_chat, think, values)


def decode(model: Any, ids: list[list[int]], sample: bool, limit: int,
           is_chat: bool, think: bool, values: tuple) -> list[Row]:
    width = max(map(len, ids))
    top_ids, probs, greedy, sequences = values
    outputs = []
    for x, idx, prob, argmax, both in zip(
        ids, top_ids.tolist(), probs.tolist(), greedy.tolist(), sequences.tolist(), strict=True
    ):
        if both[:width] != [PAD_ID] * (width - len(x)) + x:
            raise ValueError("Unexpected prompt IDs")
        new = both[width:]
        if not 1 <= len(new) <= limit:
            raise ValueError("Unexpected output length")
        if not sample and new[0] != argmax:
            raise ValueError("First token differs from raw argmax")
        if is_chat:
            result = finish(model.tokenizer, new, think)
        else:
            result = dict(input_ids=x, output_ids=new, text=model.tokenizer.decode(new, skip_special_tokens=False),
                          first=model.tokenizer.decode([new[0]], skip_special_tokens=False),
                          argmax=argmax, top_ids=idx, top_probs=prob, top=[model.tokenizer.decode([i]) for i in idx])
        outputs.append(result)
    return outputs


def ordinary(model: Any, out: Row, save: Callable) -> None:
    """Verify batched unwrapped readings and the two reply modes with non-health inputs."""
    tokenizer = model.tokenizer
    facts = read(DATA / "facts.json")["prompts"]
    out.update(phase="prepare", pad_id=tokenizer.pad_token_id, stop_id=tokenizer.eos_token_id, batches=[])
    save()
    for name, sample, limit in [("ordinary", False, 8), ("greedy", False, 96), ("sample", True, 96)]:
        raw = name == "ordinary"
        texts = [p if raw else chat(p) for p, *_ in facts]
        ids = [pieces(tokenizer, text) for text in texts]
        out["phase"] = name
        save()
        start = time.monotonic()
        rows = invoke(model, ids, sample, limit, is_chat=not raw)
        out["batches"].append(dict(name=name, elapsed=round(time.monotonic() - start, 2),
                                   inputs=ids, rows=rows))
        save()
    out.update(outcome="complete", phase="complete")
    save()


def screen(model: Any, out: Row, save: Callable) -> None:
    """Only the unreserved, explicitly pinned raw prefixes. Keep every returned token."""
    from . import digest
    from .bank import PATH, unpack
    from .reserve import reserved

    plan = read(DATA / "screen_plan.json")
    work = read(DATA / "work.json")
    keys = work["keys"]
    size = work["batch_size"]
    allowed = set(plan["keys"])
    if (work["operation"] != "screen" or not 1 <= size <= 48 or not keys or len(keys) != len(set(keys))
            or not set(keys) <= allowed or reserved() & allowed
            or plan["inventory"] != digest(PATH) or plan["reservation"] != digest(DATA / "reserve.json")):
        raise ValueError("Invalid screen request")
    prompts = unpack()["prompts"]
    out.update(phase="tokenize", batch=size, rows={}, timings=[])
    save()
    ids = {k: pieces(model.tokenizer, prompts[k]) for k in keys}
    out["phase"] = "screen"
    save()
    for offset in range(0, len(keys), size):
        chunk = keys[offset:offset+size]
        start = time.monotonic()
        results = invoke(model, [ids[k] for k in chunk], False, 8)
        out["rows"].update(zip(chunk, results, strict=True))
        out["timings"].append(round(time.monotonic() - start, 2))
        save()
    out.update(outcome="complete", phase="complete")
    save()
