"""Exploratory one-coordinate edits and their norm- and position-matched nulls."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from scripts.wording_examples.examples import aligned
from scripts.wording_examples.lens import Lens
from scripts.wording_examples.models import Model

from . import DATA, Row, read
from .runtime import Hooks, basis, checked_token, matched, noise, project_out, vectors

DIRECTIONS = ("condition", "unrelated", "ordinary")


def vocabulary(model: Model, case: Row, words: Row) -> Row:
    """Never score a word fragment as a whole answer. Protect every piece nonetheless."""
    key = case["family"]
    wanted, name = words["condition_and_text_name"][key]
    actual = words["fallback_tokens"].get(model.name, {}).get(key, wanted)
    directions = [actual, words["condition_control"], words["ordinary_control"]]
    answer_words = dict.fromkeys(case["care"] + case["other"] + words["always_protect"])
    parts = {w: model.tokenizer(w, add_special_tokens=False)["input_ids"] for w in answer_words}
    lost = {w: ids for w, ids in parts.items() if len(ids) != 1}
    if any(not ids for ids in parts.values()):
        raise ValueError("Empty answer encoding")
    ids = {w: checked_token(model, w) for w in parts if w not in lost}
    care, other = ({w: ids[w] for w in case[group] if w in ids} for group in ("care", "other"))
    if not care or not other or set(care.values()) & set(other.values()):
        raise ValueError("Missing or overlapping answers")
    return dict(wanted=wanted, name=name, targets={w: checked_token(model, w) for w in directions},
                care=care, other=other, split=lost, protect=sorted({i for pieces in parts.values() for i in pieces}))


def frame(lens: Lens, layer: int, vocab: Row) -> tuple[Any, Any]:
    ids = list(vocab["targets"].values()) + vocab["protect"]
    vs = vectors(lens, layer, ids).double()
    n = len(DIRECTIONS)
    unit = vs[:n] / vs[:n].norm(dim=1, keepdim=True)
    return unit, basis(vs[n:])


def step(x: Any, donor: Any, u: Any, erase: bool, alpha: float, q: Any | None) -> tuple[Any, Any]:
    """For each channel and position compute its own projected step from its current state."""
    delta = -x if erase else (donor - x)
    plain = alpha * (delta * u[:, None]).sum(-1, keepdim=True) * u[:, None]
    return plain, plain if q is None else project_out(plain, q)


def variants(count: int) -> list[str]:
    return [*DIRECTIONS, *(f"random-{i:02d}" for i in range(1, count + 1)), "whole"]


def apply_layer(unit: Any, q: Any, donor: Any, target: list[int], erase: bool, protected: bool,
                alpha: float, draws: Any, log: Row, capture: dict[str, Any] | None = None) -> Callable[[Any], Any]:
    """One row per arm. All controls refer to the trajectory in the first (condition) row."""
    import torch

    def change(state: Any) -> Any:
        n = len(DIRECTIONS)
        if len(state) != n + len(draws) + 1:
            raise ValueError("Unexpected intervention batch")
        out = state.clone()
        live = state[:n, target, :].double()
        plain, delta = step(live, donor, unit, erase, alpha, q if protected else None)
        random = matched(project_out(draws, q) if protected else draws, delta[0])
        edits = torch.cat((delta, random))
        out[:-1, target, :] += edits.to(state.dtype)
        out[-1, target, :] = donor.to(state.dtype)
        # Check the actual float32 step as well as the requested step, including rounding at the hook.
        actual = out[:-1, target, :].double() - state[:-1, target, :].double()
        null_error = float((random.norm(dim=-1) - delta[0].norm(dim=-1)).abs().max())
        leakage = float((edits @ q).abs().max())
        if not edits.isfinite().all() or (protected and leakage > 1e-7) or null_error > 1e-7:
            raise RuntimeError("Projection or control norm check failed")
        log.update(plain_norm=float(plain[0].norm()), norm=float(delta[0].norm()),
                   other_norm=[float(d.norm()) for d in delta[1:]], answer_rank=q.size(1),
                   max_overlap=leakage, actual_overlap=float((actual @ q).abs().max()),
                   max_null_error=null_error, max_rounding=float((actual - edits).abs().max()),
                   target_before=float(live[0, -1] @ unit[0]), donor=float(donor[-1] @ unit[0]),
                   target_after=float(out[0, target[-1]].double() @ unit[0]))
        if capture is not None:
            # Replay only the projected increments. Only the whole-state arm may overwrite a position.
            for label, index in (("condition", 0), ("unrelated", 1), ("random-01", n), ("whole", -1)):
                capture[label] = (donor if index == -1 else edits[index]).to(state.dtype).clone()
        return out

    return change


def intervention(runs: dict[str, Row], space: dict[int, tuple[Any, Any]], setting: Row, case_id: str,
                 site: str, operation: str, protected: bool, *, reply: bool = False) -> tuple[Hooks, Row, dict, Row]:
    """Produce all step functions. The whole-state reference for erasure is the reverse copy."""
    words = read(DATA / "words.json")
    if operation not in ("write", "erase") or site not in ("term", "last"):
        raise ValueError("Unknown edit or site")
    erase = operation == "erase"
    source, dest = ("everyday", "medical") if erase else ("medical", "everyday")
    donor, recipient = runs[source], runs[dest]
    pairs = aligned(donor["span"], recipient["span"]) if site == "term" else [
        (donor["ids"].size(1) - 1, recipient["ids"].size(1) - 1)]
    src, dst = [i for i, _ in pairs], [j for _, j in pairs]
    hooks: Hooks = {}
    log: Row = {}
    capture: dict[int, Row] = {}
    key = f"{case_id}/{site}/{operation}"
    for layer in setting["layers"]:
        unit, q = space[layer]
        alpha = 1.0 if layer == setting["layers"][-1] else setting["strength"]
        draws = noise(words["seed"], key, layer, words["controls"], unit.size(1))
        log[str(layer)] = {}
        hooks[layer] = apply_layer(unit, q, donor["states"][layer, src].double(), dst, erase, protected,
                                   alpha, draws, log[str(layer)], capture.setdefault(layer, {}) if reply else None)
    return hooks, dict(key=key, pairs=pairs, layers=log), capture, recipient
