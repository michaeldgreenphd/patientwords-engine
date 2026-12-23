"""Exploratory Stage 0. The only prompts used to choose edit settings are nonmedical."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from scripts.wording_examples.lens import Lens
from scripts.wording_examples.models import Model

from . import DATA, LOCK, MODELS, Row, digest, read, write
from .runtime import best, checked_token, forward, matched, noise, self_check, vectors


def settings(plan: Row, blocks: int) -> list[Row]:
    out = []
    for strength in plan["strengths"]:
        for start, stop in plan["bands"]:
            layers = list(range(round(start * blocks), min(blocks - 2, round(stop * blocks)) + 1))
            if len(layers) < 2:
                raise ValueError("Need at least two intermediate blocks")
            out.append(dict(strength=strength, layers=layers))
    return out


def assess(plan: Row, grid: list[Row], rows: list[Row]) -> Row:
    if len(rows) != len(plan["prompts"]) or [r["prompt"] for r in rows] != [p[0] for p in plan["prompts"]]:
        raise ValueError("Calibration prompts incomplete or out of order")
    if any(len(r["variants"]) != len(grid) for r in rows):
        raise ValueError("Incomplete calibration grid")
    scores = []
    for i, option in enumerate(grid):
        hits = {}
        for name in ("swap", "random"):
            hits[name] = sum(r["clean"]["word"] != p[4] and r["variants"][i][name]["word"] == p[4]
                             for r, p in zip(rows, plan["prompts"]))
        scores.append(dict(**option, **hits))
    winner = max(range(len(scores)), key=lambda i: scores[i]["swap"])
    chosen = scores[winner]
    passed = chosen["swap"] >= plan["minimum_hits"] and chosen["random"] <= plan["maximum_random"]
    return dict(n=len(rows), scores=scores, winner=winner, chosen=chosen, passed=passed)


def swap_delta(clean: Any, current: Any, v: Any, alpha: float) -> Any:
    """V has one column for each token. Clamp against the clean, exchanged coordinates."""
    import torch

    pinv = torch.linalg.pinv(v)
    goal = (clean @ pinv.T).flip(-1)
    return alpha * ((goal - current @ pinv.T) @ v.T)


def intervention(layer: int, clean: Any, v: Any, draw: Any, grid: list[Row]) -> Callable[[Any], Any]:
    def edit(state: Any) -> Any:
        result = state.clone()
        for i, cell in enumerate(grid):
            if layer not in cell["layers"]:
                continue
            alpha = 1.0 if layer == cell["layers"][-1] else cell["strength"]
            delta = swap_delta(clean.double(), state[2 * i].double(), v, alpha)
            result[2 * i] += delta.to(state.dtype)
            result[2 * i + 1] += matched(draw, delta)[0].to(state.dtype)
        return result

    return edit


def run(model: Model, lens: Lens) -> Iterator[Row]:
    plan = read(DATA / "calibration.json")
    grid = settings(plan, len(model.layers))
    layers = sorted({i for c in grid for i in c["layers"]})
    runs = []
    for text, source, target, old, new in plan["prompts"]:
        tokens = [checked_token(model, w) for w in (source, target, old, new)]
        ids = model.ids(text)
        if len(set(tokens)) != 4 or ids[0].tolist().count(tokens[0]) != 1:
            raise ValueError(f"Invalid calibration prompt {text}")
        states, lp = model.states(ids)
        native = lens.unembed(states[-1, -1:])
        error = float((native[0] - lp).abs().max())
        probe = lens.read(states[-2, -1:], len(model.layers) - 2, "jacobian")[0]
        if error > 0.001 or not probe.isfinite().all() or not native.isfinite().all():
            raise ValueError(f"Bad final readout on {text}")
        record = dict(prompt=text, token_ids=tokens, clean=best(model, lp), final_max_error=error,
                      penultimate=model.top(probe, 8), source_answer_rank=int((probe > probe[tokens[2]]).sum()) + 1)
        runs.append(dict(record=record, ids=ids, states=states, logp=lp))
    if sum(r["record"]["source_answer_rank"] <= 100 for r in runs) < 2:
        raise ValueError("Fewer than two expected answers in the top 100 of the late lens")
    print("Checked native and penultimate readouts", [r["record"]["source_answer_rank"] for r in runs])
    for item in runs:
        row, ids, states = item["record"], item["ids"], item["states"]
        row["self_max_error"] = self_check(model, item, layers, list(range(ids.size(1))))
        hooks = {}
        for i in layers:
            v = vectors(lens, i, row["token_ids"][:2]).double().T
            draw = noise(plan["seed"], row["prompt"], i, 1, v.size(0))
            hooks[i] = intervention(i, states[i], v, draw, grid)
        scores = forward(model, ids, hooks, 2 * len(grid))
        row["variants"] = [dict(swap=best(model, scores[2 * k]), random=best(model, scores[2 * k + 1]))
                           for k in range(len(grid))]
        yield row


def summarize(path: Path) -> Row:
    path = path.resolve()
    payload = read(path)
    model = payload["model"]["model"]
    plan = read(DATA / "calibration.json")
    pin = read(DATA / "pins.json")["lenses"][model]
    if (not payload["complete"] or payload["job"]["kind"] != "calibrate"
            or not pin.items() <= payload["lens"].items() or payload["job"]["model"] != model):
        raise ValueError(f"Invalid calibration record {path}")
    grid = settings(plan, len(payload["lens"]["layers"]) + 1)
    return dict(model=model, path=str(path.relative_to(DATA)), sha256=digest(path),
                **assess(plan, grid, payload["rows"]))


def freeze(files: list[Path]) -> Row:
    summaries = [summarize(p) for p in files]
    if sorted(s["model"] for s in summaries) != sorted(MODELS):
        raise ValueError("Need exactly one complete calibration per model")
    return dict(status="exploratory", plan_sha256=digest(DATA / "calibration.json"),
                models={r["model"]: r for r in summaries})


def checked_lock() -> Row:
    result = read(LOCK)
    if result != freeze([DATA / v["path"] for v in result["models"].values()]):
        raise ValueError("Recorded settings disagree with Stage 0")
    return result


if __name__ == "__main__":
    import sys

    if LOCK.exists():
        raise SystemExit("Stage 0 is already frozen")
    write(LOCK, freeze([Path(p) for p in sys.argv[1:]]), indent=2)
