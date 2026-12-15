"""Position mapping and exploratory interventions on the model's observed hooks."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from typing import Any

from . import Case
from .rules import Head

Hook = tuple[str, Callable[..., Any]]


def offsets_for_span(ids: list[int], raw_ids: list[int], offsets: list[tuple[int, int]],
                     start: int, stop: int) -> list[int]:
    """Map character offsets into this exact forward pass, accounting for its start token."""
    extra = len(ids) - len(raw_ids)
    if extra not in (0, 1) or ids[extra:] != raw_ids or len(raw_ids) != len(offsets):
        raise ValueError("Tokenization does not match the forward pass")
    if stop <= start:
        raise ValueError("Empty span")
    result = [i + extra for i, (a, b) in enumerate(offsets) if a < stop and b > start and b > a]
    if not result or result[-1] >= len(ids) - 1:
        raise ValueError("The marked span needs tokens and a following prediction site")
    return result


def token_span(model: Any, case: Case, frame: int, term: str, tokens: Any) -> list[int]:
    """Find the inserted text by the slot, never by a substring search or shared suffix."""
    prefix, suffix = case["rewordings"][frame - 1]["carrier"].split("{term}")
    encoded = model.tokenizer(prefix + term + suffix, add_special_tokens=False, return_offsets_mapping=True)
    return offsets_for_span(tokens[0].tolist(), list(encoded["input_ids"]), encoded["offset_mapping"],
                            len(prefix), len(prefix) + len(term))


def filler_tokens(model: Any, case: Case, frame: int, changed: Any, span: list[int],
                  options: list[str]) -> tuple[str, Any]:
    """Match the number and positions of inserted tokens and both surrounding regions."""
    first = next(matching_fillers(model, case, frame, changed, span, options), None)
    if first is None:
        raise ValueError(f"No token-matched filler for {case['id']} frame {frame}")
    return first


def matching_fillers(model: Any, case: Case, frame: int, changed: Any, span: list[int],
                     options: list[str]) -> Iterator[tuple[str, Any]]:
    """Return every distinct match in fixed order for the exploratory rerun."""
    original = changed[0].tolist()
    for text in dict.fromkeys(options):
        tokens = model.to_tokens(case["rewordings"][frame - 1]["carrier"].format(term=text))
        ids = tokens[0].tolist()
        if (len(original) == len(ids) and ids[:span[0]] == original[:span[0]]
                and ids[span[-1] + 1:] == original[span[-1] + 1:]
                and token_span(model, case, frame, text, tokens) == span):
            yield text, tokens


def residual(layer: int) -> str:
    return f"blocks.{layer}.hook_resid_post"


def discover(model: Any) -> dict[str, list[str]]:
    """Record the installed inventory before resolving any optional hook."""
    names = sorted(model.hook_dict)
    print("Installed model hooks", *names, sep="\n", flush=True)
    found = {}
    for kind, suffix in (("head", "attn.hook_z"), ("score", "attn.hook_attn_scores"),
                         ("pattern", "attn.hook_pattern"), ("input", "hook_resid_pre")):
        exact = [f"blocks.{layer}.{suffix}" for layer in range(model.cfg.n_layers)]
        if set(exact) <= set(names):
            found[kind] = exact
    return found


def copy_state(name: str, cache: Any, src: int, dst: int) -> Hook:
    def patch(act: Any, hook: Any = None) -> Any:
        act[0][dst] = cache[name][0][src]
        return act

    return name, patch


def copy_all(name: str, cache: Any) -> Hook:
    def patch(act: Any, hook: Any = None) -> Any:
        if act.shape != cache[name].shape:
            raise ValueError("Whole-state replacement requires equally long inputs")
        return cache[name].clone()

    return name, patch


def heads(names: list[str], chosen: Iterable[Head], cache: Any = None) -> list[Hook]:
    """Modify the head vectors before their linear output projection, at the last token only."""
    selected: dict[int, list[int]] = {}
    for layer, index in chosen:
        selected.setdefault(layer, []).append(index)
    hooks = []
    for layer, indices in selected.items():
        name = names[layer]

        def edit(act: Any, hook: Any = None, slots: list[int] = indices, key: str = name) -> Any:
            for head in slots:
                if cache is None:
                    act[0, -1, head, :] = 0
                else:
                    act[0, -1, head, :] = cache[key][0, -1, head, :]
            return act

        hooks.append((name, edit))
    return hooks


def block(names: dict[str, list[str]], layers: Iterable[int], span: list[int],
          observed: dict[str, float] | None = None) -> list[Hook]:
    """Set the last query's scores to minus infinity and verify its resulting attention."""
    if not span:
        raise ValueError("Nothing to mask")

    def mask(scores: Any, hook: Any = None) -> Any:
        scores[:, :, -1, span] = float("-inf")
        return scores

    def check(pattern: Any, hook: Any = None) -> Any:
        maximum = pattern[:, :, -1, span].abs().max().item()
        if observed is not None:
            observed[hook.name] = maximum
        if maximum != 0:
            raise ValueError("Masked positions received attention")
        return pattern

    return [pair for layer in layers for pair in
            ((names["score"][layer], mask), (names["pattern"][layer], check))]
