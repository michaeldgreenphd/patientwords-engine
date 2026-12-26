"""Calls to a hosted model through nnsight: write replies, read states, read words from states.

The same functions run on a small local model in the tests (remote=False). Interventions are kept
short because nnsight sends their source to the server. No weights are read and no gradients are taken.
"""

from __future__ import annotations

import time
from typing import Any

from . import Row

PASSES = (range(6), range(6, 18), range(18, 24))  # Stored layers of Inkling 2 Mini: before, looped three times, after.
VISITS = 48


def part(visit: int) -> str:
    """The part of the looped model that a visit belongs to."""
    if visit < 6:
        return "before"
    if visit < 42:
        return f"pass {(visit - 6) // 12 + 1}"
    return "after"


def padded(ids: list[list[int]], places: list[list[int]]) -> tuple[Any, Any]:
    """Row and column indices for places counted from the end of each prompt (-1 is the last token)."""
    import torch

    width = max(map(len, ids))
    if len({len(p) for p in places}) != 1 or any(not -len(i) <= p < 0 for i, ps in zip(ids, places, strict=True) for p in ps):
        raise ValueError("Every prompt needs the same number of places, counted from its end")
    columns = torch.tensor([[width + p for p in ps] for ps in places])
    return torch.arange(len(ids))[:, None].expand_as(columns), columns


def open_to(ids: list[list[int]], blocked: list[list[tuple[int, int, int, int]]]) -> Any:
    """Which token may look at which, for prompts padded on the left: prompt x 1 x looking token x token looked at.

    `blocked` lists per prompt (first, last, first, last): the tokens of the first range cannot look at those of the second. Places
    are counted from the end of the prompt, and both ends belong to a range.
    """
    import torch

    width = max(map(len, ids))
    allowed = torch.tril(torch.ones(width, width, dtype=torch.bool))[None, None].repeat(len(ids), 1, 1, 1)
    for number, (prompt, cuts) in enumerate(zip(ids, blocked, strict=True)):
        for first, last, start, end in cuts:
            if not -len(prompt) <= start <= end < first <= last < 0:
                raise ValueError("A token can only be kept from looking at tokens before it")
            allowed[number, :, width + first:width + last + 1, width + start:width + end + 1] = False
        padding = width - len(prompt)
        allowed[number, :, :, :padding] = False
        allowed[number, :, range(padding), range(padding)] = True  # A row without any open place gives no number.
    return allowed


def write_replies(model: Any, ids: list[list[int]], limit: int, seed: int | None, pad: int, stop: int | list[int],
                  remote: bool = True, temperature: float = 0.7, top_p: float = 0.95) -> tuple[list[list[int]], Row]:
    """One reply per prompt. Without a seed the likeliest token is taken at every step."""
    import torch

    settings: Row = dict(max_new_tokens=limit, do_sample=seed is not None, pad_token_id=pad, eos_token_id=stop)
    if seed is not None:
        settings.update(temperature=temperature, top_p=top_p, top_k=0)
    start = time.monotonic()
    number = seed or 0
    with model.generate(ids, remote=remote, **settings) as tracer:
        torch.manual_seed(number)
        written = tracer.result.save()
    replies, shape = new_tokens(ids, written.tolist(), stop)
    return replies, dict(cost(tracer), wall=round(time.monotonic() - start, 2), **shape)


def new_tokens(ids: list[list[int]], rows: list[list[int]], stop: int | list[int]) -> tuple[list[list[int]], Row]:
    """What was written after each prompt, up to its stop token, and the size of the request. The prompts come back padded on the left."""
    width, stops = max(map(len, ids)), {stop} if isinstance(stop, int) else set(stop)
    replies = []
    for prompt, row in zip(ids, rows, strict=True):
        if row[width - len(prompt):width] != prompt:
            raise ValueError("The returned prompt differs from the one sent")
        new = row[width:]
        end = next((i for i, t in enumerate(new) if t in stops), len(new))
        replies.append(new[:end + 1] if end < len(new) else new)
    return replies, dict(width=width, steps=len(rows[0]) - width)


def cost(tracer: Any) -> Row:
    """What the service says a job used. Only numbers are kept."""
    meta = getattr(getattr(tracer, "backend", None), "meta", None) or {}
    return {str(k): v for k, v in meta.items() if isinstance(v, (int, float))} if isinstance(meta, dict) else {}


def score_ends(model: Any, ids: list[list[int]], ends: list[int], cap: float | None = None, remote: bool = True) -> list[list[float]]:
    """Log probability of each of the last `ends[i]` tokens of every row, given everything that stands before it."""
    import torch

    most = max(ends)
    if any(len(row) <= most for row in ids):
        raise ValueError("A prompt is shorter than the longest ending")
    wanted = torch.tensor([row[-most:] for row in ids])[..., None]
    with model.trace(ids, remote=remote, logits_to_keep=most + 1):  # The word odds are worked out only where they are needed.
        parts = []
        for piece, want in zip(model.lm_head.output[:, -most - 1:-1].split(16), wanted.split(16), strict=True):  # Saves memory.
            logits = piece.float()
            if cap:
                logits = cap * torch.tanh(logits / cap)
            parts.append(logits.log_softmax(-1).gather(-1, want.to(logits.device))[..., 0].cpu())
        found: Any = torch.cat(parts)
        found = found.save()
    return [row[most - end:] for row, end in zip(found.tolist(), ends, strict=True)]


def score_words(model: Any, ids: list[list[int]], words: list[list[int]], cap: float | None = None, remote: bool = True) -> list[list[float]]:
    """Log probability of each of the tokens `words[i]` right after row `i`. All lists of words are equally long."""
    import torch

    wanted = torch.tensor(words)
    with model.trace(ids, remote=remote, logits_to_keep=1):
        logits = model.lm_head.output[:, -1].float()
        if cap:
            logits = cap * torch.tanh(logits / cap)
        found: Any = logits.log_softmax(-1).gather(-1, wanted.to(logits.device)).cpu()
        found = found.save()
    return found.tolist()


def read_loop(model: Any, ids: list[list[int]], places: list[list[int]], words: list[list[int]] | None = None, top: int = 10,
              keep: bool = True, remote: bool = True, blocked: list[list[tuple[int, int, int, int]]] | None = None) -> tuple[Row, Row]:
    """States of a looped model at 48 visits, and the words that each state would write if the loop ended there.

    `words` lists token numbers per prompt, all lists equally long. For them the log probability is returned. `blocked` closes
    attention between tokens (`open_to`). The short convolutions of this model still carry something from token to token.
    """
    import nnsight
    import torch

    rows, columns = padded(ids, places)
    wanted = torch.tensor(words)[:, None, :].expand(-1, columns.shape[1], -1) if words else None
    text = getattr(model.model, "language_model", model.model)
    head, norm, final = model.lm_head, text.norm, text.final_input
    cap = 30.0
    allowed = open_to(ids, blocked) if blocked else None
    start = time.monotonic()
    order = [i for i in PASSES[0]] + [i for _ in range(3) for i in PASSES[1]] + [i for i in PASSES[2]]
    with model.trace(ids, remote=remote) as tracer:
        states, chosen, tops, values = nnsight.save([]), nnsight.save([]), nnsight.save([]), nnsight.save([])

        def note(layer: Any, index: int) -> None:
            given, named = layer.inputs
            active, blocks = given[0], given[1]
            if allowed is not None:
                old, mask = named.get("attention_mask"), allowed.to(active.device)
                if old is not None and old.dtype != torch.bool:
                    mask = torch.zeros_like(mask, dtype=old.dtype).masked_fill(~mask, torch.finfo(old.dtype).min)
                layer.inputs = (given, {**named, "attention_mask": mask})
            active, blocks = active[rows, columns], blocks[rows, columns]
            if index % 6 == 0:
                blocks = torch.cat([blocks.to(active.device), active.unsqueeze(-2)], dim=-2)  # The layers may lie on several devices.
            out = layer.output[rows, columns]
            if keep:
                states.append(out.to(torch.float16).cpu())
            mixed = norm(final(blocks, out)[0]).to(head.weight.dtype if not remote else torch.bfloat16)
            logits = head(mixed).float()
            logp = (cap * torch.tanh(logits / cap)).log_softmax(-1)
            if wanted is not None:
                chosen.append(logp.gather(-1, wanted.to(logp.device)).to(torch.float16).cpu())
            best = logp.topk(top, dim=-1)
            tops.append(best.indices.to(torch.int32).cpu())
            values.append(best.values.to(torch.float16).cpu())

        for i in range(6):
            note(text.layers[i], i)
        for _ in tracer.iter[:3]:
            for i in range(6, 18):
                note(text.layers[i], i)
        for i in range(18, 24):
            note(text.layers[i], i)
    if len(tops) != VISITS or len(order) != VISITS:
        raise ValueError(f"Expected {VISITS} visits, got {len(tops)}")
    out: Row = dict(top=torch.stack(list(tops), 2), top_logp=torch.stack(list(values), 2))  # prompt, place, visit, rank
    if keep:
        out["states"] = torch.stack(list(states), 2)  # prompt, place, visit, width
    if words:
        out["words"] = torch.stack(list(chosen), 2)
    return out, dict(cost(tracer), wall=round(time.monotonic() - start, 2))


def read_plain(model: Any, ids: list[list[int]], places: list[list[int]], words: list[list[int]] | None = None, top: int = 10,
               keep: bool = True, remote: bool = True, blocked: list[list[tuple[int, int, int, int]]] | None = None,
               cap: float | None = None) -> tuple[Row, Row]:
    """The same reading for an ordinary model with one residual stream (states after every layer)."""
    import nnsight
    import torch

    rows, columns = padded(ids, places)
    wanted = torch.tensor(words)[:, None, :].expand(-1, columns.shape[1], -1) if words else None
    text = model.model
    head, norm = model.lm_head, text.norm
    count = model.config.num_hidden_layers
    allowed = open_to(ids, blocked) if blocked else None
    start = time.monotonic()
    with model.trace(ids, remote=remote) as tracer:
        states, chosen, tops, values = nnsight.save([]), nnsight.save([]), nnsight.save([]), nnsight.save([])
        for i in range(count):
            if allowed is not None:
                given, named = text.layers[i].inputs
                old, mask = named.get("attention_mask"), allowed.to(given[0].device)
                if old is not None and old.dtype != torch.bool:
                    mask = torch.zeros_like(mask, dtype=old.dtype).masked_fill(~mask, torch.finfo(old.dtype).min)
                text.layers[i].inputs = (given, {**named, "attention_mask": mask})
            state = text.layers[i].output
            state = (state[0] if isinstance(state, tuple) else state)[rows, columns]
            if keep:
                states.append(state.to(torch.float16).cpu())
            logits = head(norm(state)).float()
            if cap:
                logits = cap * torch.tanh(logits / cap)
            logp = logits.log_softmax(-1)
            if wanted is not None:
                chosen.append(logp.gather(-1, wanted.to(logp.device)).to(torch.float16).cpu())
            best = logp.topk(top, dim=-1)
            tops.append(best.indices.to(torch.int32).cpu())
            values.append(best.values.to(torch.float16).cpu())
    out: Row = dict(top=torch.stack(list(tops), 2), top_logp=torch.stack(list(values), 2))
    if keep:
        out["states"] = torch.stack(list(states), 2)
    if words:
        out["words"] = torch.stack(list(chosen), 2)
    return out, dict(cost(tracer), wall=round(time.monotonic() - start, 2))


# What goes in of the difference between two prompts: all of it, its part along the line, all but that part, as much as that part along a random
# direction, and its part along a second line (a check).
KINDS = {"whole": (1.0, 0.0, 0.0, 0.0), "along": (0.0, 1.0, 0.0, 0.0), "rest": (1.0, -1.0, 0.0, 0.0), "random": (0.0, 0.0, 1.0, 0.0),
         "second": (0.0, 0.0, 0.0, 1.0)}


def exchange(model: Any, ids: list[list[int]], shared: int, changes: list[Row], lines: Any, second: Any, chance: Any, words: list[int],
             cap: float | None = None, remote: bool = True) -> tuple[Row, Row]:
    """Log probability of the tokens `words` after each prompt, and after prompts that get states of another one at a single layer.

    Every prompt ends with the same `shared` tokens, and only the states at these are changed. A change names the prompt that is changed (`into`),
    the one that the states come from (`of`), the `layer`, the `kind` (`KINDS`) and the row of `chance` that serves as random direction. `lines`
    and `second` hold one direction per layer. All directions have length one. `along` in the answer says where each unchanged prompt lies on
    the line: layer x prompt x shared token.
    """
    import nnsight
    import torch

    if len({tuple(row[-shared:]) for row in ids}) != 1:
        raise ValueError("The prompts end differently")
    clean, text = len(ids), model.model
    plan: dict[int, list[tuple[float, ...]]] = {}
    for number, c in enumerate(changes):
        plan.setdefault(c["layer"], []).append((clean + number, c["of"], c["chance"], *KINDS[c["kind"]]))
    tables = {layer: torch.tensor(rows, dtype=torch.float64) for layer, rows in plan.items()}
    wanted, layers = torch.tensor(words), len(lines)
    start = time.monotonic()
    with model.trace(ids + [ids[c["into"]] for c in changes], remote=remote, logits_to_keep=1, use_cache=False) as tracer:
        places = nnsight.save([])
        for i in range(layers):
            state = text.layers[i].output
            state = state[0] if isinstance(state, tuple) else state
            line = lines[i].to(state.device).float()
            places.append((state[:clean, -shared:].float() @ line).cpu())
            if i in tables:
                table = tables[i].to(state.device)
                into, of, by = table[:, 0].long(), table[:, 1].long(), table[:, 2].long()
                whole, along, other, check = (table[:, n, None, None].float() for n in (3, 4, 5, 6))
                own = state[into, -shared:].float()
                gap = state[of, -shared:].float() - own
                size, beside = (gap @ line)[..., None], second[i].to(state.device).float()
                aside = chance.to(state.device).float()[by][:, None]
                state[into, -shared:] = (own + whole * gap + along * size * line + other * size * aside
                                         + check * (gap @ beside)[..., None] * beside).to(state.dtype)
        logits = model.lm_head.output[:, -1].float()
        if cap:
            logits = cap * torch.tanh(logits / cap)
        found: Any = logits.log_softmax(-1)[:, wanted.to(logits.device)].cpu()
        found = found.save()
    return dict(words=found, along=torch.stack(list(places))), dict(cost(tracer), wall=round(time.monotonic() - start, 2))


def write_exchanged(model: Any, ids: list[list[int]], shared: int, changes: list[Row], layer: int, line: Any, second: Any, chance: Any, limit: int,
                    seed: int | None, pad: int, stop: int | list[int], remote: bool = True, temperature: float = 0.7, top_p: float = 0.95) -> tuple[list[list[int]], Row]:
    """Replies to the unchanged prompts and to the changed ones (`exchange`), all at one layer. The change is made once, while the prompt is read.

    Later tokens see it because they look back at the changed ones. So a reply has to be written in one request.
    """
    import torch

    if len({tuple(row[-shared:]) for row in ids}) != 1:
        raise ValueError("The prompts end differently")
    clean, text, number = len(ids), model.model, seed or 0
    table = torch.tensor([(clean + n, c["of"], c["chance"], *KINDS[c["kind"]]) for n, c in enumerate(changes)], dtype=torch.float64)
    rows = ids + [ids[c["into"]] for c in changes]
    settings: Row = dict(max_new_tokens=limit, do_sample=seed is not None, pad_token_id=pad, eos_token_id=stop)
    if seed is not None:
        settings.update(temperature=temperature, top_p=top_p, top_k=0)
    start = time.monotonic()
    with model.generate(rows, remote=remote, **settings) as tracer:
        torch.manual_seed(number)
        state = text.layers[layer].output
        state = state[0] if isinstance(state, tuple) else state
        facts = table.to(state.device)
        into, of, by = facts[:, 0].long(), facts[:, 1].long(), facts[:, 2].long()
        whole, along, other, check = (facts[:, n, None, None].float() for n in (3, 4, 5, 6))
        near, beside, aside = line.to(state.device).float(), second.to(state.device).float(), chance.to(state.device).float()[by][:, None]
        own = state[into, -shared:].float()
        gap = state[of, -shared:].float() - own
        size = (gap @ near)[..., None]
        state[into, -shared:] = (own + whole * gap + along * size * near + other * size * aside + check * (gap @ beside)[..., None] * beside).to(state.dtype)
        written = tracer.result.save()
    replies, shape = new_tokens(rows, written.tolist(), stop)
    return replies, dict(cost(tracer), wall=round(time.monotonic() - start, 2), **shape)


def write_shifted(model: Any, ids: list[list[int]], layer: int, lines: Any, start: Any, hold: Any, limit: int, seed: int | None, pad: int,
                  stop: int | list[int], remote: bool | str = True, temperature: float = 0.7, top_p: float = 0.95) -> tuple[list[list[int]], Row]:
    """One reply per prompt while the states at the output of one layer are moved along a line: at the end of the prompt, and at every token of the reply.

    `lines` holds one direction of length one per prompt. `start` (prompts x k) says how far the state at each of the last k tokens of the prompt is moved,
    `hold` (one number per prompt) how far the state at every token of the reply is. The change is made anew at every step, so a reply has to be written in
    one request. A loop over more steps than the longest reply has is cut off by the library, with a warning, and nothing after it runs. So the result is
    taken in an invoke of its own.
    """
    import torch

    line, first, later = (torch.as_tensor(x).float() for x in (lines, start, hold))
    if not len(ids) == len(line) == len(first) == len(later) or (line.dim(), first.dim(), later.dim()) != (2, 2, 1):
        raise ValueError("Every prompt needs its own line, start and hold")
    if not torch.allclose(line.norm(dim=-1), torch.ones(len(line)), atol=1e-3):
        raise ValueError("Every line needs the length one")
    if len({tuple(row[-first.shape[1]:]) for row in ids}) != 1:
        raise ValueError("The prompts end differently")
    text, number = model.model, seed or 0
    settings: Row = dict(max_new_tokens=limit, do_sample=seed is not None, pad_token_id=pad, eos_token_id=stop)
    if seed is not None:
        settings.update(temperature=temperature, top_p=top_p, top_k=0)
    begun = time.monotonic()
    with model.generate(remote=remote, **settings) as tracer:
        with tracer.invoke(ids):
            torch.manual_seed(number)
            for step in tracer.iter[:limit]:  # Step 0 reads the whole prompt, every later step the token that was written last.
                state = text.layers[layer].output
                state = state[0] if isinstance(state, tuple) else state
                far = (later[:, None] if step else first).to(state.device)
                near = state[:, -far.shape[1]:]
                state[:, -far.shape[1]:] = (near.float() + far[..., None] * line.to(state.device)[:, None]).to(state.dtype)
        with tracer.invoke():
            written = tracer.result.save()
    replies, shape = new_tokens(ids, written.tolist(), stop)
    return replies, dict(cost(tracer), wall=round(time.monotonic() - begun, 2), **shape)


SIX = 6  # Tokens of the full stop and of "What should I do?", which close every message.


def spans_of(ids: list[list[int]], spans: list[int], after: int) -> tuple[int, Any]:
    """The longest of the sentences that stand before the last `SIX + after` tokens, and which columns before these tokens belong to the sentence of each prompt."""
    import torch

    if len({tuple(row[-after - SIX:]) for row in ids}) != 1:
        raise ValueError("The prompts end differently")
    if any(not 0 < span <= len(row) - after - SIX for row, span in zip(ids, spans, strict=True)):
        raise ValueError("A sentence is empty or longer than its prompt")
    most = max(spans)
    return most, torch.tensor([[column >= most - span for column in range(most)] for span in spans])


def read_spans(model: Any, ids: list[list[int]], spans: list[int], after: int, layers: list[int], remote: bool = True) -> tuple[Any, Row]:
    """The mean state of the last `spans[i]` tokens before the closing `SIX` of the message, and the states of these six: prompt x layer x 7 x width.

    `after` is the number of tokens that follow the message. Only for ordinary models.
    """
    import nnsight
    import torch

    most, inside = spans_of(ids, spans, after)
    text, start = model.model, time.monotonic()
    with model.trace(ids, remote=remote, logits_to_keep=1) as tracer:
        found = nnsight.save([])
        for i in layers:
            state = text.layers[i].output
            state = (state[0] if isinstance(state, tuple) else state).float()
            weight = inside.to(state.device).float()
            mean = (state[:, -after - SIX - most:-after - SIX] * weight[..., None]).sum(1) / weight.sum(1, keepdim=True)
            found.append(torch.cat([mean[:, None], state[:, -after - SIX:-after]], 1).to(torch.float16).cpu())
    return torch.stack(list(found), 1), dict(cost(tracer), wall=round(time.monotonic() - start, 2))


def exchange_message(model: Any, ids: list[list[int]], spans: list[int], after: int, changes: list[Row], layers: list[int], lines: Any, second: Any, chance: Any,
                     words: list[int], study: tuple[int, Any, int], cap: float | None = None, remote: bool = True) -> tuple[Row, Row]:
    """As `exchange`, but the states change only at words of the message: at its closing `SIX` tokens, and with `wide` also in the sentence before them.

    The six tokens are the same in every prompt and trade places one by one. Sentences differ in length, so every token of the sentence is moved by the same amount,
    the difference between the mean states of the two sentences. `layer` in a change is a place in `layers`. `lines` and `second` hold a direction of length one per
    layer and place (the sentence, then the six tokens), `chance` one more for each value of `chance` in a change. `study` is a layer, a line and a token, counted from
    the end: `lies` in the answer says where this token of every row lies on that line.
    """
    import nnsight
    import torch

    most, inside = spans_of(ids, spans, after)
    clean, text = len(ids), model.model
    plan: dict[int, list[tuple[float, ...]]] = {}
    for number, c in enumerate(changes):
        plan.setdefault(layers[c["layer"]], []).append((clean + number, c["into"], c["of"], c["chance"], c["wide"], *KINDS[c["kind"]]))
    tables = {layer: torch.tensor(rows, dtype=torch.float64) for layer, rows in plan.items()}
    near = {layer: (lines[n].to(torch.float16), second[n].to(torch.float16), chance[:, n].to(torch.float16)) for n, layer in enumerate(layers)}
    wanted, (goal, own_line, token) = torch.tensor(words), study
    start = time.monotonic()
    with model.trace(ids + [ids[c["into"]] for c in changes], remote=remote, logits_to_keep=1, use_cache=False) as tracer:
        lies = nnsight.save([])
        for i in sorted({*tables, goal}):
            state = text.layers[i].output
            state = state[0] if isinstance(state, tuple) else state
            if i in tables:
                table = tables[i].to(state.device)
                row, into, of, by = (table[:, n].long() for n in range(4))
                wide, whole, along, other, check = (table[:, n, None, None].float() for n in range(4, 9))
                line, beside, aside = (x.to(state.device).float() for x in near[i])
                weight = inside.to(state.device).float()
                mean = (state[:clean, -after - SIX - most:-after - SIX].float() * weight[..., None]).sum(1) / weight.sum(1, keepdim=True)
                held = torch.cat([mean[:, None], state[:clean, -after - SIX:-after].float()], 1)
                gap = held[of] - held[into]
                move = (whole * gap + along * (gap * line).sum(-1, keepdim=True) * line + other * (gap * line).sum(-1, keepdim=True) * aside[by]
                        + check * (gap * beside).sum(-1, keepdim=True) * beside)
                state[row, -after - SIX:-after] = (state[row, -after - SIX:-after].float() + move[:, 1:]).to(state.dtype)
                state[row, -after - SIX - most:-after - SIX] = (state[row, -after - SIX - most:-after - SIX].float()
                                                                + wide * weight[into][..., None] * move[:, :1]).to(state.dtype)
            if i == goal:
                lies.append((state[:, token].float() @ own_line.to(state.device).float()).cpu())
        logits = model.lm_head.output[:, -1].float()
        if cap:
            logits = cap * torch.tanh(logits / cap)
        found: Any = logits.log_softmax(-1)[:, wanted.to(logits.device)].cpu()
        found = found.save()
    return dict(words=found, lies=lies[0]), dict(cost(tracer), wall=round(time.monotonic() - start, 2))


def write_exchanged_message(model: Any, ids: list[list[int]], spans: list[int], after: int, changes: list[Row], layer: int, line: Any, second: Any, chance: Any,
                            limit: int, seed: int | None, pad: int, stop: int | list[int], remote: bool | str = True, temperature: float = 0.7,
                            top_p: float = 0.95) -> tuple[list[list[int]], Row]:
    """Replies to the unchanged prompts and to the changed ones, when the states change only at words of the message (`exchange_message`), all at one layer.

    `line` and `second` hold one direction per place, `chance` the same for each value of `chance` in a change. The change is made once, while the prompt is read.
    The block repeats that of `exchange_message`, because the service runs it without the functions of this file.
    """
    import torch

    most, inside = spans_of(ids, spans, after)
    clean, text, number = len(ids), model.model, seed or 0
    table = torch.tensor([(clean + n, c["into"], c["of"], c["chance"], c["wide"], *KINDS[c["kind"]]) for n, c in enumerate(changes)], dtype=torch.float64)
    rows, closing = ids + [ids[c["into"]] for c in changes], SIX
    settings: Row = dict(max_new_tokens=limit, do_sample=seed is not None, pad_token_id=pad, eos_token_id=stop)
    if seed is not None:
        settings.update(temperature=temperature, top_p=top_p, top_k=0)
    start = time.monotonic()
    with model.generate(rows, remote=remote, **settings) as tracer:
        torch.manual_seed(number)
        state = text.layers[layer].output
        state = state[0] if isinstance(state, tuple) else state
        facts = table.to(state.device)
        row, into, of, by = (facts[:, n].long() for n in range(4))
        wide, whole, along, other, check = (facts[:, n, None, None].float() for n in range(4, 9))
        near, beside, aside = (x.to(state.device).float() for x in (line, second, chance))
        weight = inside.to(state.device).float()
        mean = (state[:clean, -after - closing - most:-after - closing].float() * weight[..., None]).sum(1) / weight.sum(1, keepdim=True)
        held = torch.cat([mean[:, None], state[:clean, -after - closing:-after].float()], 1)
        gap = held[of] - held[into]
        size = (gap * near).sum(-1, keepdim=True)
        move = whole * gap + along * size * near + other * size * aside[by] + check * (gap * beside).sum(-1, keepdim=True) * beside
        state[row, -after - closing:-after] = (state[row, -after - closing:-after].float() + move[:, 1:]).to(state.dtype)
        state[row, -after - closing - most:-after - closing] = (state[row, -after - closing - most:-after - closing].float()
                                                                + wide * weight[into][..., None] * move[:, :1]).to(state.dtype)
        written = tracer.result.save()
    replies, shape = new_tokens(rows, written.tolist(), stop)
    return replies, dict(cost(tracer), wall=round(time.monotonic() - start, 2), **shape)
