"""Exploratory layer readouts from modules. No parameters, gradients or direct weight access."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from . import DATA, Row, digest, encode, read
from .bank import code
from .design import cases_facts, locate
from .generate import chat, pieces
from .work import WORK, outstanding, runs, schedule

DEPTH = ("mixed", "active", "moe")
POSITIONS = ("phrase", "last")
PLANS = ("depth_facts", "depth_clinical", "depth_checks")


def observe(model: Any, ids: list[list[int]], positions: list[int], watch: list[int]) -> tuple:
    import nnsight
    import torch

    rows = [i for i in range(len(ids)) for _ in POSITIONS]
    columns = [p for i in positions for p in (i, -1)]
    llm = model.model.language_model
    head = model.lm_head
    softcap = model.logit_softcap
    with model.trace(ids, remote=True, logits_to_keep=1) as tracer:
        readings = nnsight.save([])

        def record(layer, number):
            args = layer.inputs[0]
            incoming, blocks = args[0][rows, columns], args[1][rows, columns]
            if number % 6 == 0:
                blocks = torch.cat([blocks, incoming.unsqueeze(-2)], -2)
            moe = layer.post_attention_layernorm.inputs[0][0][rows, columns]
            active = layer.output[rows, columns]
            mixed = llm.final_input(blocks, active)[0]
            variants = torch.stack((mixed.float(), active.float(), moe.float()), 1)
            normalized = llm.norm(variants).to(active)
            logits = softcap(head(normalized).float())
            logp = logits.log_softmax(-1)
            best, tokens = logp.topk(8)
            readings.append((tokens, best, logp[:, :, watch]))
            return logits

        for i in range(6):
            record(llm.layers[i], i)
        for _ in tracer.iter[:3]:
            for i in range(6, 18):
                record(llm.layers[i], i)
        for i in range(18, 24):
            final = record(llm.layers[i], i)
        reference = model.output.logits[:, -1].float()
        last_difference = (reference - final[1::2, 0]).abs().amax(-1).save()
        prediction = reference.argmax(-1).save()
    if len(readings) != 48:
        raise ValueError("Missing visits")
    return readings, last_difference, prediction


def vocabulary(tokenizer: Any, contrasts: list[list[str]]) -> Row:
    """Exact single-token forms. Never allow a short prefix to count as the whole word."""
    table = {}
    for side in contrasts:
        for label in side:
            word = label.strip()
            for surface in (word, word.capitalize()):
                for prefix in ("", " "):
                    form = prefix + surface
                    if form not in table:
                        encoded = pieces(tokenizer, form)
                        first = tokenizer.decode(encoded[:1], skip_special_tokens=False)
                        table[form] = dict(ids=encoded, first=first)
    exact, proxy = [set(), set()], [set(), set()]
    for idx, side in enumerate(contrasts):
        forms = {w.strip().casefold() for w in side}
        for form, r in table.items():
            if form.strip().casefold() not in forms:
                continue
            if len(r["ids"]) == 1:
                exact[idx].add(r["ids"][0])
            elif sum(c.isalpha() for c in r["first"]) >= 4:
                proxy[idx].add(r["ids"][0])
    widened = [e | p for e, p in zip(exact, proxy, strict=True)]
    shared = widened[0] & widened[1]
    return dict(forms=table, exact=[sorted(s - shared) for s in exact],
                widened=[sorted(s - shared) for s in widened], shared=sorted(shared))


def facts() -> Row:
    items = {}
    for name, c in cases_facts().items():
        for i in (0, 1):
            text, span = c["prompts"][i], c["spans"][i]
            if i == 0 and code(text) in items:
                continue
            meanings = [[c["wanted"]], [c["original"]]]
            items[code(text)] = dict(name=name, text=text, span=span, chat=False, original=i == 1,
                                     meanings=meanings if i == 0 else meanings[::-1])
    return dict(status="exploratory", items=items)


def prepare(name: str, size: int = 4) -> None:
    if name not in PLANS:
        raise ValueError("Unknown plan")
    path = DATA / f"{name}.json"
    schedule("depth", outstanding("depth", list(read(path)["items"])), plan=name, sha256=digest(path), batch_size=size)


def run(model: Any, out: Row, save: Callable) -> None:
    work = read(WORK)
    if work["plan"] not in PLANS or work["operation"] != "depth" or not 1 <= work["batch_size"] <= 12:
        raise ValueError("Unknown depth job")
    path = DATA / (work["plan"] + ".json")
    if work["sha256"] != digest(path):
        raise ValueError("Unverified plan")
    plan = read(path)["items"]
    keys = work["keys"]
    if not keys or len(set(keys)) != len(keys) or not set(keys) <= set(plan):
        raise ValueError("Unknown request")
    tokenizer = model.tokenizer
    out.update(phase="tokenize", plan=work["plan"], sha256=digest(path), rows={}, timings=[])
    save()
    size = work["batch_size"]
    for offset in range(0, len(keys), size):
        chunk = keys[offset:offset+size]
        prompts = []
        end = []
        spec = []
        for k in chunk:
            item = plan[k]
            question = item["text"]
            text = chat(question) if item["chat"] else question
            if "<|" in question or code(text) != k:
                raise ValueError("Unexpected prompt")
            shift = text.index(question)
            ids, positions = locate(tokenizer, text, [j+shift for j in item["span"]])
            v = vocabulary(tokenizer, item["meanings"])
            spec.append(dict(ids=ids, positions=positions, vocabulary=v))
            prompts.append(ids)
            end.append(positions[-1])
        watch = sorted({i for r in spec for side in r["vocabulary"]["widened"] for i in side})
        out["phase"] = "depth"
        save()
        start = time.monotonic()
        observations, difference, predictions = observe(model, prompts, end, watch)
        data = [[t.tolist() for t in entry] for entry in observations]
        for j, k in enumerate(chunk):
            selected = sorted({i for side in spec[j]["vocabulary"]["widened"] for i in side})
            take = [watch.index(i) for i in selected]
            top_ids: dict[str, str] = {}
            visits = []
            for idx, logp, subset in data:
                observed = []
                for z in (2*j, 2*j+1):
                    for m in range(len(DEPTH)):
                        for t in idx[z][m]:
                            if str(t) not in top_ids:
                                top_ids[str(t)] = tokenizer.decode([t])
                        observed.append([idx[z][m], logp[z][m], [subset[z][m][v] for v in take]])
                visits.append(observed)
            out["rows"][k] = dict(spec[j], selected=selected, decoded=top_ids, visits=visits,
                                   final_id=predictions[j].item(), check=difference[j].item())
        out["timings"].append(round(time.monotonic()-start, 2))
        save()
    out.update(outcome="complete", phase="complete")
    save()


def readouts() -> dict[str, Row]:
    out = {}
    for run_id, d in runs("depth"):
        for key, r in d.get("rows", {}).items():
            if key in out or len(r["visits"]) != 48:
                raise ValueError("Repeated or missing trajectory")
            out[key] = dict(r, run=run_id)
    return out


if __name__ == "__main__":
    (DATA / "depth_facts.json").write_bytes(encode(facts()))
    print(len(facts()["items"]), "unique prompts")
