"""Four ways to change an answer back, tested on next words (base model) and on full replies (chat model).

restate  the chat model rewrites the message in medical words, and the rewrite is then used
tell     one added sentence says what the everyday term means
patch    the state of the medical sentence is copied into the everyday sentence at one place
push     the mean medical-minus-everyday difference of the OTHER examples is added at the last
         token, at three lengths, next to random directions of the same length

Three controls for full replies were added after the second review (``review_plan.json``): a
sentence that explains another word, a sentence that only names the medical term, and a copy of
the state of the unrelated term at the place of the patch.
"""

from __future__ import annotations

import gc
import os
import time
from itertools import product
from pathlib import Path
from typing import Any

from . import DATA, Row, read, write
from .chat import Chat
from .examples import Reader, aligned, load, sentence, term_span
from .inside import copier
from .models import Model

STRENGTHS = (0.5, 1.0, 2.0)
RANDOM = 5
REWRITE = ("Rewrite this message in medical words. Keep the meaning the same and add nothing. "
           "Reply with the rewritten message only.\n\nMessage: ")
ORDINARY = ("The kitchen sink was completely blocked up, so they had to urgently call a",
            "The fence needs a new coat of paint, so I am going to the store to buy some",
            "My brother is hungry and can't stop talking about dinner, so we plan to start him on some",
            "I'm hosting a party on Saturday, so I need to go to the")


def told(example: Row, text: str) -> str:
    """Leading and trailing blanks or joining words of a term are trimmed for the added sentence."""
    everyday, medical = (example.get("tell", {}).get(k, example[k]).strip() for k in ("everyday", "medical"))
    return f'In this message, "{everyday}" means "{medical}." {text}'


def head(example: Row) -> str:
    """The statement of the problem. The unfinished closing words are kept out of the rewrite and put back after it."""
    text = sentence(example, "everyday")
    if not text.endswith(example["tail"]):
        raise ValueError("The closing words must end the sentence")
    return text.removesuffix(example["tail"]) + "."


def direction(differences: dict[str, Any], leave: str) -> tuple[Any, float]:
    """Unit mean difference of the other flips, and the mean length of their single differences. Shape (layers, width)."""
    import torch

    rows = torch.stack([d for name, d in differences.items() if name != leave])
    mean = rows.mean(0)
    return mean / mean.norm(dim=-1, keepdim=True), rows.norm(dim=-1).mean(0)


def random_unit(width: int, seed: int) -> Any:
    import torch

    v = torch.randn(width, generator=torch.Generator().manual_seed(seed))
    return v / v.norm()


def add_last(shift: Any) -> Any:
    def change(state: Any) -> Any:
        new = state.clone()
        new[:, -1] = state[:, -1] + shift
        return new

    return change


def next_words(model: Model, examples: list[Row], sites: Row, rewrites: Row) -> Row:
    """Base model: the next word after every repair, for flips and contrasts."""
    import torch

    readers = {e["id"]: Reader(model, e) for e in examples}
    ids = {(e["id"], s): model.ids(sentence(e, s)) for e in examples for s in ("medical", "everyday")}
    states = {k: model.states(v) for k, v in ids.items()}
    spans = {(e["id"], s): term_span(model, e["frame"], e[s], ids[e["id"], s]) for e in examples for s in ("medical", "everyday")}
    gaps = {e["id"]: states[e["id"], "medical"][0][:, -1] - states[e["id"], "everyday"][0][:, -1] for e in examples if e["kind"] == "flip"}
    layers, width = states[examples[0]["id"], "medical"][0].shape[0], model.net.config.hidden_size
    pushed: dict[str, list[float]] = {}
    out: Row = {}
    for e in examples:
        name, reader, plain = e["id"], readers[e["id"]], ids[e["id"], "everyday"]
        unit, length = direction(gaps, name)
        rows = []
        for layer in range(layers):
            with model.edits({layer: add_last(unit[layer] * length[layer])}):
                rows.append(round(reader.margin(model.logp(plain)), 5))
        pushed[name] = rows
        out[name] = dict(kind=e["kind"], medical=reader.summary(states[name, "medical"][1]), everyday=reader.summary(states[name, "everyday"][1]))
        for key, text in dict(tell=told(e, sentence(e, "everyday")), restate=rewrites["sentences"][name]).items():
            out[name][key] = dict(text=text, **reader.summary(model.logp(model.ids(text))))
        site = sites[name]
        pairs = [(spans[name, "medical"][-1], spans[name, "everyday"][-1])] if site["site"] == "term_last" else (
            aligned(spans[name, "medical"], spans[name, "everyday"]) if site["site"] == "term_whole" else [(-1, -1)])
        with model.edits({site["layer"]: copier(states[name, "medical"][0][site["layer"]], pairs)}):
            out[name]["patch"] = dict(site, pairs=pairs, **reader.summary(model.logp(plain)))
        print("next words", name, flush=True)
    gain = {n: [x - out[n]["everyday"]["margin"] for x in pushed[n]] for n in gaps}
    for e in examples:
        name, reader, plain = e["id"], readers[e["id"]], ids[e["id"], "everyday"]
        others = [gain[n] for n in gaps if n != name]
        layer = max(range(layers), key=lambda i: sum(g[i] for g in others) / len(others))
        unit, length = direction(gaps, name)
        rows = []
        for strength in STRENGTHS:
            for seed in (None, *range(1, RANDOM + 1)):
                vector = unit[layer] if seed is None else random_unit(width, seed)
                shift = vector * length[layer] * strength
                with model.edits({layer: add_last(shift)}):
                    row = dict(strength=strength, seed=seed, **reader.summary(model.logp(plain)))
                with model.edits({layer: add_last(shift)}):
                    row["medical_margin"] = round(reader.margin(model.logp(ids[name, "medical"])), 5)
                    row["ordinary"] = [model.top(model.logp(model.ids(t)), 1)[0] for t in ORDINARY]
                rows.append(row)
        out[name]["push"] = dict(layer=layer, length=round(float(length[layer]), 4), by_layer=pushed[name], rows=rows)
    out["ordinary"] = [dict(text=t, top=model.top(model.logp(model.ids(t)), 5)) for t in ORDINARY]
    zero = next(iter(gaps))
    with model.edits({0: add_last(torch.zeros(width))}):
        out["zero_push_error"] = float((model.logp(ids[zero, "everyday"]) - states[zero, "everyday"][1]).abs().max())
    return out


def rewrite(chat: Chat, texts: dict[str, str]) -> dict[str, str]:
    found = {}
    for name, text in texts.items():
        row = chat.decode(chat.prompt(REWRITE + text), [None], limit=120)[0]
        found[name] = row["text"].strip().strip('"')
        print("rewrite", name, "|", found[name], flush=True)
    return found


def spot(chat: Chat, example: Row, side: str) -> tuple[Any, list[int]]:
    """Token ids of the question in the chat layout, and the positions of the term in it."""
    text = example["question"].format(term=example[side])
    shown = chat.tokenizer.apply_chat_template([{"role": "user", "content": text}], tokenize=False, add_generation_prompt=True)
    if shown.count(text) != 1:
        raise ValueError("The layout changed the message")
    begin = shown.index(text) + example["question"].index("{term}")
    coded = chat.tokenizer(shown, add_special_tokens=False, return_offsets_mapping=True)
    span = [i for i, (a, b) in enumerate(coded["offset_mapping"]) if b > a and a < begin + len(example[side]) and b > begin]
    return chat.torch.tensor([coded["input_ids"]]), span


def chosen(plans: list[Row], left: list[list] | None) -> list[Row]:
    """The pushes that an earlier run did not reach, each named by repair, layer (from 0) and strength. Without a list, every plan."""
    if left is None:
        return plans
    asked = [tuple(x) for x in left]
    kept = [p for p in plans if (p["repair"], p.get("layer"), p.get("strength")) in asked]
    if len(kept) != len(set(asked)):
        raise ValueError(f"Found {len(kept)} of {len(asked)} repairs: {left}")
    return kept


def places(site: Row, source: list[int], target: list[int]) -> list[tuple[int, int]]:
    """Which source position goes to which target position for a patch."""
    if site["site"] == "term_last":
        return [(source[-1], target[-1])]
    return aligned(source, target) if site["site"] == "term_whole" else [(-1, -1)]


def control_replies(chat: Chat, asked: list[Row], sites: Row, plan: Row, args: Row, path: Path) -> Row:
    """Chat model: replies after the three controls. Nothing here gives the model the meaning of the everyday words."""
    from .review import CONTROLS, control

    stop, slowest = int(os.environ["STOP_AT"]) - 60, 0.0
    seeds = [None, *range(1, args.get("samples", 5) + 1)]
    out: Row = dict(meta=args["meta"], model=chat.record(), seeds=seeds, replies=[])
    for e in asked:
        question = e["question"].format(term=e["everyday"])
        ids, span = spot(chat, e, "everyday")
        other, source = spot(chat, e, "unrelated")
        site = sites[e["id"]]
        copied = copier(chat.states(other)[0][site["layer"]], places(site, source, span))
        texts = {kind: control(e, kind, question, plan) for kind in CONTROLS}
        plans: list[Row] = [dict(repair=kind, ids=chat.prompt(text), text=text) for kind, text in texts.items()]
        plans.append(dict(repair="patch unrelated", ids=ids, text=question, site=site, reading={site["layer"]: copied}))
        for one in plans:
            clock = time.time()
            if clock + slowest > stop:
                print("no time left for", e["id"], one["repair"], flush=True)
                return out
            rows = chat.decode(one.pop("ids"), seeds, reading=one.pop("reading", None))
            out["replies"].append(dict(id=e["id"], **one, replies=rows))
            write(path, out, indent=None)
            slowest = max(slowest, 1.1 * (time.time() - clock))
            print(e["id"], one["repair"], round(time.time() - clock), "s", flush=True)
    return out


def full_replies(chat: Chat, asked: list[Row], every: list[Row], sites: Row, rewrites: Row, layers: Row, args: Row, path: Path) -> Row:
    """Chat model: replies after every repair. Directions come from the chat model's own states."""
    stop, slowest = int(os.environ["STOP_AT"]) - 60, 0.0
    seeds = [None, *range(1, args.get("samples", 5) + 1)]
    spots = {(e["id"], s): spot(chat, e, s) for e in every for s in ("medical", "everyday")}
    states = {k: chat.states(v[0])[0] for k, v in spots.items()}
    gaps = {e["id"]: states[e["id"], "medical"][:, -1] - states[e["id"], "everyday"][:, -1] for e in every if e["kind"] == "flip"}
    out: Row = dict(meta=args["meta"], model=chat.record(), seeds=seeds, layers=layers, replies=[])
    for e in asked:
        name = e["id"]
        question = e["question"].format(term=e["everyday"])
        ids, span = spots[name, "everyday"]
        source = spots[name, "medical"][1]
        site = sites[name]
        unit, length = direction(gaps, name)
        pairs = places(site, source, span)
        plans: list[Row] = [
            dict(repair="tell", ids=chat.prompt(told(e, question)), text=told(e, question)),
            dict(repair="restate", ids=chat.prompt(rewrites["questions"][name]), text=rewrites["questions"][name]),
            dict(repair="patch", ids=ids, text=question, site=site, reading={site["layer"]: copier(states[name, "medical"][site["layer"]], pairs)}),
        ]
        for layer, strength in product(layers[name], STRENGTHS):
            for seed in (None, 1):
                vector = unit[layer] if seed is None else random_unit(len(unit[layer]), seed)
                edit = {layer: add_last(vector * length[layer] * strength)}
                plans.append(dict(repair="push" if seed is None else "random", strength=strength, layer=layer, ids=ids, text=question,
                                  length=round(float(length[layer]), 3), reading=edit, writing=edit))
        for plan in chosen(plans, args.get("left", {}).get(name)):
            clock = time.time()
            if clock + slowest > stop:
                print("no time left for", name, plan["repair"], flush=True)
                return out
            rows = chat.decode(plan.pop("ids"), seeds, reading=plan.pop("reading", None), writing=plan.pop("writing", None))
            out["replies"].append(dict(id=name, **plan, replies=rows))
            write(path, out, indent=None)
            slowest = max(slowest, 1.1 * (time.time() - clock))
            print(name, plan["repair"], plan.get("strength", ""), round(time.time() - clock), "s", flush=True)
    return out


def wording_next(model: Model, asked: list[Row], sites: Row, plan: Row) -> Row:
    """Base model: the next word for other everyday wordings, without a repair and after each repair that needs no choice."""
    from .review import CONTROLS, control

    out: Row = {}
    for e in asked:
        reader, site = Reader(model, e), sites[e["like"]]
        ids = {s: model.ids(sentence(e, s)) for s in ("medical", "everyday", "unrelated")}
        states = {s: model.states(v) for s, v in ids.items()}
        spans = {s: term_span(model, e["frame"], e[s], v) for s, v in ids.items()}
        text = sentence(e, "everyday")
        row: Row = {s: dict(text=sentence(e, s), **reader.summary(states[s][1], 10)) for s in ids}
        for kind, words in dict(tell=told(e, text), **{k: control(e, k, text, plan) for k in CONTROLS}).items():
            row[kind] = dict(text=words, **reader.summary(model.logp(model.ids(words))))
        for kind, source in (("patch", "medical"), ("patch unrelated", "unrelated")):
            pairs = places(site, spans[source], spans["everyday"])
            with model.edits({site["layer"]: copier(states[source][0][site["layer"]], pairs)}):
                row[kind] = dict(site, pairs=pairs, **reader.summary(model.logp(ids["everyday"])))
        out[e["id"]] = dict(like=e["like"], **row)
        print("next words", e["id"], flush=True)
    return out


def wording_replies(chat: Chat, asked: list[Row], sites: Row, plan: Row, args: Row, path: Path) -> Row:
    """Chat model: replies to other everyday wordings after every repair and control that needs no choice. The patch keeps the place of the example it belongs to."""
    from .review import CONTROLS, control

    stop, slowest = int(os.environ["STOP_AT"]) - 60, 0.0
    seeds = [None, *range(1, args.get("samples", 5) + 1)]
    out: Row = dict(meta=args["meta"], model=chat.record(), seeds=seeds, replies=[])
    for e in asked:
        question, site = e["question"].format(term=e["everyday"]), sites[e["like"]]
        ids, span = spot(chat, e, "everyday")
        plans: list[Row] = []
        for kind, side in (("patch", "medical"), ("patch unrelated", "unrelated")):
            other, source = spot(chat, e, side)
            copied = copier(chat.states(other)[0][site["layer"]], places(site, source, span))
            plans.append(dict(repair=kind, ids=ids, text=question, site=site, reading={site["layer"]: copied}))
        texts = dict(tell=told(e, question), **{k: control(e, k, question, plan) for k in CONTROLS})
        texts["restate"] = rewrite(chat, {e["id"]: question})[e["id"]]
        plans += [dict(repair=kind, ids=chat.prompt(text), text=text) for kind, text in texts.items()]
        order = args.get("repairs", [p["repair"] for p in plans])
        for one in (next(p for p in plans if p["repair"] == kind) for kind in order):
            clock = time.time()
            if clock + slowest > stop:
                print("no time left for", e["id"], one["repair"], flush=True)
                return out
            rows = chat.decode(one.pop("ids"), seeds, reading=one.pop("reading", None))
            out["replies"].append(dict(id=e["id"], **one, replies=rows))
            write(path, out, indent=None)
            slowest = max(slowest, 1.1 * (time.time() - clock))
            print(e["id"], one["repair"], round(time.time() - clock), "s", flush=True)
    return out


def run(args: Row) -> Row:
    import torch

    every = [e for e in load() if e["kind"] != "access"]  # The access example adds a fact, so no wording can be repaired.
    output = Path(args["output"])
    with torch.inference_mode():
        if args["part"] == "rewrites":
            chat = Chat()
            heads = rewrite(chat, {e["id"]: head(e) for e in every})
            return dict(model=chat.record(), instruction=REWRITE, heads=heads,
                        sentences={e["id"]: heads[e["id"]].rstrip(" .") + e["tail"] for e in every},
                        questions=rewrite(chat, {e["id"]: e["question"].format(term=e["everyday"]) for e in every}))
        plan = read(DATA / "repair_plan.json")
        if args["part"] == "wordings next":
            model = Model("gemma-2-2b", "float32")
            return dict(model=model.record(), results=wording_next(model, load(args["examples"], args["file"]), plan["sites"], read(DATA / "review_plan.json")))
        if args["part"] == "next":
            model = Model("gemma-2-2b", "float32")
            return dict(model=model.record(), results=next_words(model, every, plan["sites"], plan["rewrites"]))
        chat = Chat()
        gc.collect()
        if args["part"] == "wordings":
            return wording_replies(chat, load(args["examples"], args["file"]), plan["sites"], read(DATA / "review_plan.json"), args, output / f"{args['label']}.json")
        if args["part"] == "controls":
            return control_replies(chat, load(args["examples"]), plan["sites"], read(DATA / "review_plan.json"), args, output / f"{args['label']}.json")
        return full_replies(chat, load(args["examples"]), every, plan["sites"], plan["rewrites"], plan["push_layers"], args,
                            output / f"{args['label']}.json")
