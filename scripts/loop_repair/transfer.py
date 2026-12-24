"""Exploratory simultaneous within-batch state copies. Only model activations are addressed."""

from __future__ import annotations

import math
from typing import Any

from . import Row
from .generate import PAD_ID, STOP_ID, finish

CHECKPOINTS = [5, 11, 17, 23, 29, 35, 41, 47]


def trace(model: Any, layout: Row, watch: list[int], limit: int = 8, sample: bool = False,
          continuation: bool = False, seed: int | None = None, backend: Any = None) -> tuple:
    """One prefill, then free generation. Each intervention targets a specific occurrence.

    The optional continuation supplies a single extra space after the cue. In that
    run we read the TWO preceding distributions, without moving the copy site.
    """
    import nnsight

    ids = layout["ids"]
    sites, compare, permutation = (layout[k] for k in ("sites", "compare", "permutation"))
    monitor = layout.get("monitor")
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
        import torch
        kwargs.update(temperature=0.7, top_p=0.95, top_k=0)
    with model.generate(ids, remote=True, backend=backend, **kwargs) as tracer:
        distances = nnsight.save([])
        records = nnsight.save([])

        def record(tensor):
            rows, dst, base, donor, src = monitor
            changed = tensor[rows, dst].float()
            untouched = tensor[base, dst].float()
            origin = tensor[donor, src].float()
            records.append(((origin-untouched).norm(dim=1), (changed-untouched).norm(dim=1),
                            (changed-origin).norm(dim=1)))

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
            return active

        if first or monitor:
            state = exchange(layers[5], 5, 0) if first else layers[5].output
            if monitor:
                record(state)
        if mid or bank or monitor:
            for step in tracer.iter[:3]:
                if bank and step > 0 and ("bank", 6, step+1) in sites:
                    for call in tracer.iter[[(step-1)*12]]:
                        past = message_input.inputs[0]
                        assign(past[0], sites["bank", 6, step+1])
                        assign(past[1], sites["bank", 6, step+1])
                for number in (8, 11, 14, 17):
                    if number in mid:
                        state = exchange(layers[number], number, step+1)
                    elif monitor and number in (11, 17):
                        state = layers[number].output
                    if monitor and number in (11, 17):
                        record(state)
        if last or monitor:
            state = exchange(layers[23], 23, 0) if last else layers[23].output
            if monitor:
                record(state)
        scores = model.output.logits[:, -count:].float()
        if sample and seed is not None:
            torch.manual_seed(seed)
        maximum = (scores - scores[compare]).abs().amax(dim=(1, 2)).save()
        unnormalized = scores[:, :, watch].save()
        probabilities = scores.log_softmax(-1)
        selected_logits = probabilities[:, :, watch].save()
        token = scores[:, 0].argmax(-1).save()
        sequence = tracer.result.save()
    if backend is not None:
        return ()
    return maximum, selected_logits, unnormalized, token, sequence, records, distances


def routes(layout: Row, records: list) -> dict[int, list]:
    """For each visited output, keep distances (base to donor, edit to base, edit to donor).

    The two sites are the phrase and the end of the input. These are state
    distances, with no claim about a particular word or interpretation.
    """
    if layout.get("monitor") is None:
        if records:
            raise ValueError("Unexpected route measurement")
        return {}
    if len(records) != len(CHECKPOINTS):
        raise ValueError("Missing block output")
    rows = layout["monitor"][0]
    result: dict[int, list] = {}
    for record in records:
        measurements = list(zip(*(col.tolist() for col in record), strict=True))
        if len(measurements) != len(rows) or len(rows) % 2 or len(record) != 3:
            raise ValueError("Wrong route count")
        for i in range(0, len(rows), 2):
            if rows[i] != rows[i+1]:
                raise ValueError("Unpaired location")
            pair = measurements[i:i+2]
            if not all(math.isfinite(x) and x >= 0 for site in pair for x in site):
                raise ValueError("Non-finite route")
            result.setdefault(rows[i], []).append(pair)
    return result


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
            sample: bool = False, continuation: bool = False, seed: int | None = None) -> Row:
    """The only values kept are outputs, selected log probabilities and check statistics."""
    values = trace(model, layout, watch, limit, sample, continuation, seed)
    return decode(model, layout, watch, is_chat, sample, continuation, values)


async def overlapping(model: Any, layout: Row, watch: list[int], limit: int = 8, is_chat: bool = False,
                      sample: bool = False, continuation: bool = False, seed: int | None = None) -> Row:
    """Identical trace. Wait on the current request without blocking another transfer."""
    from .service_wait import collected
    names = ("maximum", "selected_logits", "unnormalized", "token", "sequence", "records", "distances")
    values = await collected(model, trace, names, layout, watch, limit, sample, continuation, seed)
    return decode(model, layout, watch, is_chat, sample, continuation, values)


def decode(model: Any, layout: Row, watch: list[int], is_chat: bool, sample: bool, continuation: bool,
           values: tuple) -> Row:
    maximum, logits, raw, choices, sequences, recorded, distances = values
    path = routes(layout, recorded)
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
        if len(out) in path:
            record["route"] = path[len(out)]
        if is_chat:
            record.update(finish(model.tokenizer, both[width:]))
        else:
            record.update(ids=both[width:], text=model.tokenizer.decode(both[width:], skip_special_tokens=False))
        out.append(record)
    return dict(watch=watch, rows=out, norms=random_checks(distances))
