"""Exploratory Stage 2. Keep the term edit in the cached prompt, never on answer positions."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from scripts.wording_examples.chat import LIMIT, TEMPERATURE, TOP_P, Chat
from scripts.wording_examples.lens import Lens
from scripts.wording_examples.replies import seeds_of

from . import DATA, Row, read
from .edits import prepare
from .geometry import frame, intervention, variants, vocabulary
from .inputs import medical_key
from .runtime import Hooks, forward, self_check

ARMS = ("medical", "everyday", "condition", "unrelated", "random-01", "whole")
SEEDS = seeds_of(10)


def cells(cases: dict[str, Row]) -> dict[tuple[str, str], str]:
    """Reference identical medical prompts once. Every row retains all six arms."""
    keys = {}
    shared = {}
    for name, case in cases.items():
        for arm in ARMS:
            uid = f"{name}__{arm}"
            if arm == "medical":
                uid = shared.setdefault(medical_key(case), uid)
            keys[name, arm] = uid
    return keys


def prompt_change(positions: list[int], values: Any, copy: bool) -> Callable[[Any], Any]:
    def hook(state: Any) -> Any:
        result = state.clone()
        if copy:
            result[:, positions, :] = values
        else:
            result[:, positions, :] += values
        return result

    return hook


def decode(chat: Chat, ids: Any, hooks: Hooks, expected: Any) -> tuple[list[Row], Row]:
    """Compare prompt logits with and without caching on exactly the eleven-row sampling batch."""
    direct = forward(chat, ids, hooks, len(SEEDS))
    generation = []

    def observe(module: Any, args: Any, result: Any) -> None:
        if not generation:
            generation.append(result.logits[:, -1].float().log_softmax(-1).clone())

    handle = chat.net.register_forward_hook(observe)
    try:
        rows = chat.decode(ids, SEEDS, reading=hooks)
    finally:
        handle.remove()
    cached, = generation
    difference = float((cached - direct).abs().max())
    # The initial trajectory may have used a different matrix batch size. Record this error too.
    replay = float((direct - expected).abs().max())
    if not cached.isfinite().all() or difference > 0.001 or replay > 0.01:
        raise ValueError(f"Cache or prompt mismatch: cache {difference}, replay {replay}")
    if [r["seed"] for r in rows] != SEEDS or any(not 1 <= r["tokens"] <= LIMIT for r in rows):
        raise ValueError("Incomplete generation")
    return rows, dict(cached_max_error=difference, replay_max_error=replay)


def generate(chat: Chat, lens: Lens, cases: dict[str, Row], requests: list[str], setting: Row) -> Iterator[Row]:
    words = read(DATA / "words.json")
    available = set(cells(cases).values())
    if set(requests) - available:
        raise ValueError("Unexpected question or duplicate medical decode")
    grouped: dict[str, list[str]] = {}
    for item in requests:
        name, arm = item.rsplit("__", 1)
        grouped.setdefault(name, []).append(arm)
    for name, arms in grouped.items():
        case = cases[name]
        runs = prepare(chat, case, chat=True)
        vocab = vocabulary(chat, case, words)
        space = {i: frame(lens, i, vocab) for i in setting["layers"]}
        steps, log, capture, recipient = intervention(runs, space, setting, name, "term", "write", True, reply=True)
        labels = variants(words["controls"])
        predictions = forward(chat, recipient["ids"], steps, len(labels))
        positions = [j for _, j in log["pairs"]]
        checks = {s: self_check(chat, run, setting["layers"], run["span"]) for s, run in runs.items()}
        for arm in arms:
            print("Generating", name, arm, flush=True)
            run = runs["medical" if arm == "medical" else "everyday"]
            reading: Hooks = {}
            if arm in runs:
                expected = run["logp"]
            else:
                reading = {i: prompt_change(positions, values[arm], arm == "whole") for i, values in capture.items()}
                expected = predictions[labels.index(arm)]
            replies, errors = decode(chat, run["ids"], reading, expected)
            yield dict(id=name, arm=arm, prompt=run["text"], prompt_ids=run["ids"][0].tolist(),
                       span=run["span"], seed=words["seed"], self_max_error=checks, **errors,
                       decoding=dict(temperature=TEMPERATURE, top_p=TOP_P, limit=LIMIT, seeds=SEEDS),
                       intervention=log if reading else None, replies=replies)
