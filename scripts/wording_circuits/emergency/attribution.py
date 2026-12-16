"""Exploratory EAP-IG with explicit sender-to-receiver edges on shared positions.

The unmodified source and recipient have their own token lengths. Only the
integration path uses left padding. A virtual key has attention weight
proportional to its presence. No left-padding site is a scored sender.
"""

from __future__ import annotations

import json
import math
import time
from collections import defaultdict
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from statistics import mean
from typing import Any

from .. import COUNT, Row, cases
from .. import prompts as calibration_pair
from ..hooks import token_span
from ..readout import compact, output
from . import COMMON, CONTROLS, bank, inputs, prompts
from .screen import eligible, token_ids

STEPS = 5
WIDTH = 8
LAYERS = 26
D15 = "D15"
FIELDS = COMMON + ("metric clean changed gap clean_pos changed_pos sites steps "
                   "components max_edge_residual").split()


def worklist(stage: str, screen: list[Row]) -> list[tuple[str, str]]:
    if stage == "calibration":
        return [(D15, str(i)) for i in range(1, COUNT+1)]
    if stage != "discovery":
        raise ValueError("Unknown attribution stage")
    candidates = [cid for cid in eligible(screen) if int(cid[1:]) <= 4]
    if not candidates:
        raise ValueError("No eligible discovery sentences")
    return [(cid, arm) for cid in [*candidates, *CONTROLS] for arm in prompts(bank()[cid]) if arm.startswith("O")]


def align(model: Any, cid: str, arm: str) -> tuple[Any, Any, list[int], list[int], list[str]]:
    if cid == D15:
        case = cases()[D15]
        a, b, _ = calibration_pair(case, int(arm))
        clean, changed = model.to_tokens(a), model.to_tokens(b)
        start_a = token_span(model, case, int(arm), case["clinical"], clean)[-1]
        start_b = token_span(model, case, int(arm), case["patient"], changed)[-1]
        prefix = ["term"]
    else:
        example = bank()[cid]
        a, b = example["clinical"], prompts(example)[arm]
        clean, changed = model.to_tokens(a), model.to_tokens(b)
        ending = " " + example["carrier"]
        ids = model.tokenizer(ending, add_special_tokens=False)["input_ids"]
        if (not ids or not a.endswith(ending) or not b.endswith(ending)
                or clean[0, -len(ids):].tolist() != ids or changed[0, -len(ids):].tolist() != ids):
            raise ValueError("The shared ending has different tokenization")
        start_a, start_b = len(clean[0])-len(ids), len(changed[0])-len(ids)
        prefix = []
    src = list(range(start_a, len(clean[0])))
    dst = list(range(start_b, len(changed[0])))
    if len(src) != len(dst) or clean[0, src[len(prefix):]].tolist() != changed[0, dst[len(prefix):]].tolist():
        raise ValueError("Position alignment failed")
    return clean, changed, src, dst, prefix + [str(i) for i in range(len(prefix)-len(dst), 0)]


def names(layer: int) -> tuple[str, str]:
    return f"blocks.{layer}.attn.hook_z", f"blocks.{layer}.hook_mlp_out"


def cache(model: Any, tokens: Any, positions: list[int]) -> tuple[Any, Any, list[tuple[Any, Any]]]:
    """Cache unmodified endpoints. Avoid storing weights or a large derivative graph."""
    import torch

    keep = ["hook_embed", *(key for i in range(LAYERS) for key in names(i))]
    with torch.no_grad():
        logits, values = model.run_with_cache(tokens, names_filter=keep)
        senders = []
        for i in range(LAYERS):
            head, mlp = names(i)
            senders.append((values[head][0, positions].float(), values[mlp][0, positions].float()))
        return output(logits), values["hook_embed"], senders


def path_inputs(a: Any, b: Any, fraction: float) -> tuple[Any, int, float]:
    """Mix embeddings. At intermediate points extra keys have nonzero, reduced mass."""
    import torch

    difference = a.shape[1] - b.shape[1]
    if difference > 0:
        b = torch.nn.functional.pad(b, (0, 0, difference, 0))
    elif difference < 0:
        a = torch.nn.functional.pad(a, (0, 0, -difference, 0))
    value = torch.lerp(b.float(), a.float(), fraction).to(a.dtype)
    return value.requires_grad_(True), abs(difference), math.log(fraction if difference > 0 else 1 - fraction)


def rms_direction(x: Any, direction: Any, weight: Any, eps: float) -> Any:
    """Jacobian-vector product of Gemma's post-attention RMS normalization at one path point."""
    scale2 = (x*x).mean(-1)[..., None] + eps
    return weight * (direction - x*(x*direction).mean(-1)[..., None]/scale2) / scale2**0.5


def last_read(module: Any, args: tuple[Any], result: Any) -> Any:
    """Avoid differentiating unused vocabulary rows. Compare every final score first.

    Gemma applies the same independent linear map at each position after
    the last normalization. The objective uses only the final row. Calling
    forward directly avoids re-entering this temporary module hook.
    """
    trial = module.forward(args[0][:, -1:, :])
    if trial.equal(result[:, -1:, :]):
        return trial
    print("Kept full readout for this path point", flush=True)
    return result


def gradients(model: Any, tokens: Any, path: tuple[Any, int, float], selected: list[int],
              metric: Callable[[Any], Any]) -> tuple[dict[int, Any], dict[int, Any], dict[str, Any]]:
    """Isolate each attention and MLP read from the identity path through a block.

    An attention block reads the same state for query, key and value. Clones
    at the three actual normalization inputs let autograd sum just those reads.
    The final receiver consumes the unnormalized residual before the vocabulary map.
    """
    embed, extra, log_weight = path
    grads: dict[int, Any] = {}
    writes: dict[str, Any] = {}
    mixed: dict[int, Any] = {}

    def receiver(index: int) -> Callable:
        def capture(module: Any, args: tuple[Any]) -> tuple[Any]:
            def collect(g: Any) -> None:
                grads[index] = grads.get(index, 0) + g[0, selected].float()

            value = args[0].clone()
            value.register_hook(collect)
            return (value,)
        return capture

    def before_norm(index: int) -> Callable:
        def capture(module: Any, args: tuple[Any]) -> None:
            mixed[index] = args[0][0, selected].detach().float()
        return capture

    def attenuate(value: Any, hook: Any) -> Any:
        edited = value.clone()
        edited[:, :, :, :extra] += log_weight
        return edited

    def sender(value: Any, hook: Any) -> None:
        def save(g: Any) -> None:
            writes[hook.name] = g[0, selected].float()
        value.register_hook(save)

    hooks = [("hook_embed", lambda value, hook: embed)]
    with ExitStack() as stack:
        for i, block in enumerate(model.blocks):
            for module, func in ((block.ln1, receiver(2*i)), (block.ln2, receiver(2*i+1)),
                                 (block.ln1_post, before_norm(i))):
                stack.callback(module.register_forward_pre_hook(func).remove)
            if extra:
                hooks.append((f"blocks.{i}.attn.hook_attn_scores", attenuate))
            hooks.extend((key, sender) for key in names(i))
        stack.callback(model.ln_final.register_forward_pre_hook(receiver(2*LAYERS)).remove)
        stack.callback(model.unembed.register_forward_hook(last_read).remove)
        start = time.perf_counter()
        logp = output(model.run_with_hooks(tokens, fwd_hooks=hooks))
        backward = time.perf_counter()
        metric(logp).backward()
        print("Time in seconds. Forward", round(backward-start, 2),
              "backward", round(time.perf_counter()-backward, 2), flush=True)
    if (len(grads), len(mixed), len(writes)) != (2*LAYERS+1, LAYERS, 2*LAYERS):
        raise ValueError("Missing sender, receiver or attention normalization")
    return grads, mixed, writes


def estimate(model: Any, cid: str, arm: str) -> Row:
    """Sum signed outgoing edge scores separately for each position and sender."""
    import torch

    clean, changed, src, dst, sites = align(model, cid, arm)
    loga, a, send_a = cache(model, clean, src)
    logb, b, send_b = cache(model, changed, dst)
    ids = token_ids(model.tokenizer, inputs()["readout"]["tokens"])[:3]

    def metric(logp: Any) -> Any:
        if cid == D15:
            return (loga.exp().double()*(logp-loga).double()).sum()
        return logp[ids].exp().sum()

    long = clean if len(clean[0]) >= len(changed[0]) else changed
    selected = src if len(clean[0]) >= len(changed[0]) else dst
    # Per head, project the vector delta separately through the same output matrix.
    dh = torch.stack([torch.einsum("phd,hdm->phm", c[0]-d[0], block.attn.W_O.detach().float())
                      for c, d, block in zip(send_a, send_b, model.blocks, strict=True)], dim=1)
    dm = torch.stack([c[1]-d[1] for c, d in zip(send_a, send_b, strict=True)], dim=1).unsqueeze(2)
    weights = torch.stack([block.ln1_post.w.detach().float() for block in model.blocks])[None, :, None, :]
    # Receiver order is attention, MLP, attention, MLP, ..., final read.
    limit = 2*torch.arange(LAYERS)[:, None] + 1 + (torch.arange(WIDTH+1) == WIDTH)[None, :].int()
    mask = torch.arange(2*LAYERS+1)[None, None, :] >= limit[:, :, None]
    total = torch.zeros((len(sites), LAYERS, WIDTH+1), dtype=torch.float64)
    residual = 0.0
    for step in range(STEPS):
        path = path_inputs(a, b, (step + 0.5) / STEPS)
        grad, mixed, writes = gradients(model, long, path, selected, metric)
        x = torch.stack([mixed[i] for i in range(LAYERS)], dim=1).unsqueeze(2)
        projected = rms_direction(x, dh, weights, model.blocks[0].ln1_post.eps)
        deltas = torch.cat((projected, dm), dim=2)
        receive = torch.stack([grad[i] for i in range(2*LAYERS+1)], dim=1)
        edges = torch.einsum("plhd,prd->plhr", deltas, receive)
        scores = (edges * mask).sum(-1)
        direct = []
        for i, (c, d) in enumerate(zip(send_a, send_b, strict=True)):
            head, mlp = names(i)
            direct.append(torch.cat((((c[0]-d[0])*writes[head]).sum(-1),
                                     ((c[1]-d[1])*writes[mlp]).sum(-1, keepdim=True)), dim=-1))
        err = (scores - torch.stack(direct, dim=1)).abs().max().item()
        residual = max(residual, err)
        total += scores.double()/STEPS
    first, second = metric(loga).item(), metric(logb).item()
    return dict(case=cid, arm=arm, clean=first, changed=second, gap=first-second,
                clean_pos=compact(src), changed_pos=compact(dst), sites=compact(sites),
                metric="negative KL" if cid == D15 else "mass", steps=STEPS,
                components=compact(total.tolist()), max_edge_residual=residual)


def measure(model: Any, keys: list[tuple[str, str]]) -> Iterator[Row]:
    model.requires_grad_(False)
    if not model.cfg.use_normalization_before_and_after:
        raise ValueError("Unexpected post-attention normalization")
    for cid, arm in keys:
        yield estimate(model, cid, arm)


def sites(row: Row) -> dict[str, list[list[float]]]:
    """Read per-position, per-layer, per-head scores, with the MLP last."""
    labels = json.loads(row["sites"])
    values = json.loads(row["components"])
    result = dict(zip(labels, values, strict=True))
    if (len(result) != len(labels) or int(row["steps"]) != STEPS or "-1" not in result
            or any(len(v) != LAYERS or any(len(r) != WIDTH+1 or not all(map(math.isfinite, r)) for r in v)
                   for v in values)):
        raise ValueError("Invalid component dimensions or missing position")
    return result


def calibration(rows: list[Row]) -> list[tuple[float, str, int, int]]:
    expected = [(D15, str(i)) for i in range(1, COUNT+1)]
    if [(r["case"], r["arm"]) for r in rows] != expected:
        raise ValueError("Incomplete calibration")
    frames = [sites(r) for r in rows]
    shared = set.intersection(*(set(r) for r in frames))
    if "term" not in shared:
        raise ValueError("Missing term position")
    scored = [(mean(s[label][layer][head] for s in frames), label, layer, head)
              for label in shared for layer in range(LAYERS) for head in range(WIDTH+1)]
    return sorted(scored, key=lambda a: (-a[0], a[2], a[3], a[1]))


def passed(rows: list[Row]) -> bool:
    return all(label == "term" and layer <= 15 for _, label, layer, _ in calibration(rows)[:3])


def ranking(rows: list[Row], screen: list[Row]) -> list[tuple[float, int, int]]:
    if [(r["case"], r["arm"]) for r in rows] != worklist("discovery", screen):
        raise ValueError("Incomplete discovery or held-out observations in the fit")
    by_case: dict[str, list[dict[str, list[list[float]]]]] = defaultdict(list)
    for row in rows:
        if row["case"] not in CONTROLS:
            by_case[row["case"]].append(sites(row))
    scores = []
    for layer in range(LAYERS):
        for head in range(WIDTH+1):
            unit = [mean(sum(position[layer][head] for position in item.values()) for item in group)
                    for group in by_case.values()]
            scores.append((mean(unit), layer, head))
    return sorted(scores, key=lambda item: (-item[0], item[1], item[2]))
