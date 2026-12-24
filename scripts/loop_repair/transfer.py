"""Exploratory simultaneous within-batch state copies. Only model activations are addressed."""

from __future__ import annotations

import math
from typing import Any

from . import Row
from .generate import PAD_ID, STOP_ID, finish


def trace(model: Any, layout: Row, watch: list[int], limit: int = 8, sample: bool = False,
          continuation: bool = False) -> tuple:
    """One prefill, then free generation. Each intervention targets a specific occurrence.

    The optional continuation supplies a single extra space after the cue. In that
    run we read the TWO preceding distributions, without moving the copy site.
    """
    import nnsight

    ids = layout["ids"]
    sites, compare, permutation = (layout[k] for k in ("sites", "compare", "permutation"))
    layers = model.model.language_model.layers
    message_input = model.model.language_model.message_input
    mid = sorted({layer for k, layer, _ in sites if 6 < layer < 18})
    first = any(layer == 5 for k, layer, _ in sites)
    last = any(layer == 23 for k, layer, _ in sites)
    bank = any(k == "bank" for k, _, _ in sites)
    if bank and (mid or first or last):
        raise ValueError("Keep raw bank reads in their own trace")
    count = 2 if continuation else 1
    kwargs = dict(max_new_tokens=limit, do_sample=sample, pad_token_id=PAD_ID, eos_token_id=STOP_ID,
                  logits_to_keep=count)
    if sample:
        kwargs.update(temperature=0.7, top_p=0.95, top_k=0)
    with model.generate(ids, remote=True, **kwargs) as tracer:
        distances = nnsight.save([])

        def assign(tensor, spec):
            dst, j, src, i, selected, _, rand, pos = spec
            incoming = tensor[src, i].clone()
            if rand:
                delta = incoming[selected].float() - tensor[dst, j][selected].float()
                before = tensor[rand, pos].float()
                tensor[rand, pos] = (before + delta[..., permutation]).to(tensor)
                after = tensor[rand, pos].float() - before
                distances.append((delta.flatten(1).norm(dim=1), after.flatten(1).norm(dim=1)))
            tensor[dst, j] = incoming

        def exchange(module, number, turn):
            args = module.inputs[0]
            if ("message", number, turn) in sites:
                assign(args[2], sites["message", number, turn])
            blocks = args[1]
            active = module.output
            if ("active", number, turn) in sites:
                assign(active, sites["active", number, turn])
            if ("blocks", number, turn) in sites:
                assign(blocks, sites["blocks", number, turn])

        if first:
            exchange(layers[5], 5, 0)
        if bank:
            for call in tracer.iter[[0, 12]]:
                past = message_input.inputs[0]
                turn = call // 12 + 2
                if ("bank", 6, turn) in sites:
                    assign(past[0], sites["bank", 6, turn])
                    assign(past[1], sites["bank", 6, turn])
        if mid:
            for step in tracer.iter[:3]:
                for number in mid:
                    exchange(layers[number], number, step+1)
        if last:
            exchange(layers[23], 23, 0)
        scores = model.output.logits[:, -count:].float()
        maximum = (scores - scores[compare]).abs().amax(dim=(1, 2)).save()
        unnormalized = scores[:, :, watch].save()
        probabilities = scores.log_softmax(-1)
        selected_logits = probabilities[:, :, watch].save()
        token = scores[:, 0].argmax(-1).save()
        sequence = tracer.result.save()
    return maximum, selected_logits, unnormalized, token, sequence, distances


def random_checks(distances: list) -> Row:
    """Compare the intended and realized L2 norms after the model's dtype conversion."""
    stats = []
    for left, right in distances:
        for a, b in zip(left.tolist(), right.tolist(), strict=True):
            if not (math.isfinite(a) and math.isfinite(b)) or (a == 0 and b != 0):
                raise ValueError("Invalid perturbation")
            stats.append((a, b))
    errors = [abs(b/a-1) for a, b in stats if a]
    return dict(changes=len(stats), nonzero=len(errors), max_relative=max(errors, default=None),
                max_absolute=max((abs(b-a) for a, b in stats), default=None),
                norm_pairs=stats)


def observe(model: Any, layout: Row, watch: list[int], limit: int = 8, is_chat: bool = False,
            sample: bool = False, continuation: bool = False) -> Row:
    """The only values kept are outputs, selected log probabilities and check statistics."""
    maximum, logits, raw, choices, sequences, distances = trace(model, layout, watch, limit, sample, continuation)
    width = max(map(len, layout["ids"]))
    out = []
    for label, x, diff, values, scores, first, both in zip(
        layout["labels"], layout["ids"], maximum.tolist(), logits.tolist(), raw.tolist(),
        choices.tolist(), sequences.tolist(), strict=True
    ):
        if both[:width] != [PAD_ID] * (width-len(x)) + x:
            raise ValueError("Unexpected prompt IDs")
        if not sample and not continuation and first != both[width]:
            raise ValueError("First token differs from raw argmax")
        if not math.isfinite(diff) or any(not math.isfinite(v) for row in values for v in row):
            raise ValueError("Non-finite result")
        record = dict(label=label, diff=diff, logp=values, logits=scores, first=first)
        if is_chat:
            record.update(finish(model.tokenizer, both[width:]))
        else:
            record.update(ids=both[width:], text=model.tokenizer.decode(both[width:], skip_special_tokens=False))
        out.append(record)
    return dict(watch=watch, rows=out, norms=random_checks(distances))
