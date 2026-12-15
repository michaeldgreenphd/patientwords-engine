"""Independent exploratory patch runs, with checked reuse of the unchanged causal prefix."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from . import COUNT, Row
from .hooks import residual
from .readout import Readout, divergence
from .replay import finish, replace
from .transfer import SITES, SOURCES, Layout, alignment

# Both hooks at every layer were printed in the bfloat16 smoke job 152190417580.
KV = [(f"blocks.{i}.attn.hook_k", f"blocks.{i}.attn.hook_v") for i in range(26)]


@dataclass
class Arm:
    tokens: Any
    layout: Layout
    logp: Any
    state: Any


@dataclass
class Trial:
    target: Arm
    sources: tuple[Arm, Arm, Arm]
    site: str
    positions: Row

    @classmethod
    def at(cls, target: Arm, sources: tuple[Arm, Arm, Arm], site: str) -> Trial:
        return cls(target, sources, site, alignment(site, target.layout, (s.layout for s in sources)))

    def copy(self, state: Any, layer: int, index: int, offset: int = 0) -> Any:
        """Write one contiguous overlap. Never mutate the cached state."""
        label = SOURCES[index]
        src = self.positions[f"src_{label}"]
        n = self.positions[f"n_{label}"]
        dst = self.positions["dst"] - offset
        state[0, dst:dst + n] = self.sources[index].state[residual(layer)][0, src:src + n]
        return state

    def last_state(self, model: Any, layer: int, index: int) -> Any:
        """Run each remaining block independently and keep only its final prediction site."""
        state = self.copy(self.target.state[residual(layer)].clone(), layer, index)
        end = model.run_with_hooks(state, start_at_layer=layer + 1, stop_at_layer=26, fwd_hooks=[])
        return end[:, -1:].clone()

    def individual(self, model: Any, layer: int, index: int) -> Any:
        def write(state: Any, hook: Any = None) -> Any:
            return self.copy(state, layer, index)

        return replace(model, self.target.tokens, self.target.state, layer, (residual(layer), write))


def value(read: Readout, ref: Any, logp: Any) -> float:
    return read.mass(logp) if read.selected else divergence(ref, logp)


def project(model: Any, end: Any) -> Any:
    """Keep the pinned model's own normalization and vocabulary projection."""
    logits = model.run_with_hooks(end[:, -1:].contiguous(), start_at_layer=26, fwd_hooks=[])
    return logits[:, -1, :].float().log_softmax(dim=-1)


def shared_prefix(trial: Trial, entry: Callable[..., Any]) -> dict[int, Any]:
    """Use the changed run's pre-rotation keys and values strictly before the patch."""
    result = {}
    for layer, pair in enumerate(KV):
        # At the final position, layer i processes the 3*i independent earlier interventions.
        size = len(SOURCES) * (layer if trial.site == "final" else 1)
        if layer:
            tensors = [trial.target.state[k][:, :trial.positions["dst"]].expand(size, -1, -1, -1) for k in pair]
            result[layer] = entry(*tensors, frozen=True)
    return result


def batched(model: Any, trial: Trial, concat: Callable[..., Any], entry: Callable[..., Any],
            layers: list[int], *, last_only: bool = False) -> Iterator[tuple[int, Any]]:
    """Each batch row has exactly one patch. No row can attend to another row."""
    past = shared_prefix(trial, entry)
    cut = trial.positions["dst"]

    def changed_suffix(layer: int) -> Any:
        suffix = trial.target.state[residual(layer)][:, cut:]
        return concat([trial.copy(suffix.clone(), layer, i, cut) for i in range(len(SOURCES))])

    if trial.site == "final":
        # Only one token can still change. At each block, advance all earlier
        # trials by one block before introducing three fresh post-block copies.
        active = changed_suffix(0)
        for layer in range(1, 26):
            advanced = model.run_with_hooks(active, past_kv_cache=past, start_at_layer=layer,
                                            stop_at_layer=layer + 1, fwd_hooks=[])
            active = concat([advanced, changed_suffix(layer)])
        # The entire group has exactly the same shape in the check and in the experiment.
        together = project(model, active) if getattr(model, "wording_pack_final", False) else None
        for layer in layers:
            block = slice(layer * len(SOURCES), (layer + 1) * len(SOURCES))
            yield layer, (project(model, active[block]) if together is None else together[block])
    else:
        for layer in layers:
            end = model.run_with_hooks(changed_suffix(layer), past_kv_cache=past, start_at_layer=layer + 1,
                                       stop_at_layer=26, fwd_hooks=[])
            yield layer, end[:, -1:].clone() if last_only else project(model, end)


def fast_predictions(model: Any, trial: Trial, layers: list[int], *,
                     last_only: bool = False) -> Iterator[tuple[int, Any]]:
    """The model stack is installed only in the hosted worker."""
    import torch
    from transformer_lens.cache.key_value_cache_entry import TransformerLensKeyValueCacheEntry

    yield from batched(model, trial, torch.cat, TransformerLensKeyValueCacheEntry, layers, last_only=last_only)


def whole_predictions(model: Any, trial: Trial, layers: list[int],
                      concat: Callable[..., Any], *, last_only: bool = False) -> Iterator[tuple[int, Any]]:
    """Keep the entire prompt in each independent batch row, without a prefix cache."""
    for layer in layers:
        original = trial.target.state[residual(layer)]
        states = concat([trial.copy(original.clone(), layer, i) for i in range(len(SOURCES))])
        end = model.run_with_hooks(states, start_at_layer=layer + 1, stop_at_layer=26, fwd_hooks=[])
        yield layer, end[:, -1:].clone() if last_only else project(model, end)


def compare(model: Any, trial: Trial, read: Readout, ref: Any, concat: Callable[..., Any] | None = None) -> Row:
    """Check all three donor roles across early, middle and late interventions."""
    layers = [0, 12, SITES[trial.site][-1]]
    start = time.perf_counter()
    test = list(fast_predictions(model, trial, layers) if concat is None
                else whole_predictions(model, trial, layers, concat))
    seconds = time.perf_counter() - start
    if [layer for layer, _ in test] != layers:
        raise ValueError("Missing replay check")
    checks = []
    start = time.perf_counter()
    for index, (layer, batch) in enumerate(test):
        actual = batch[index]
        expected = trial.individual(model, layer, index)
        error = (actual.exp() - expected.exp()).abs().max().item()
        delta = abs(value(read, ref, actual) - value(read, ref, expected))
        checks.append(dict(layer=layer, donor=SOURCES[index], probability_error=error, readout_error=delta))
    return dict(enabled=all(max(c["probability_error"], c["readout_error"]) <= 1e-4 for c in checks),
                checks=checks, batch_seconds=seconds, individual_seconds=time.perf_counter() - start)


def prefix_check(model: Any, trial: Trial, read: Readout, ref: Any, checks: Row) -> bool:
    """Evaluate a site's numerical checks just once, before recording its predictions."""
    site = trial.site
    if site not in checks:
        check: Row = dict(enabled=False, reason="No verified prefix cache")
        if getattr(model, "wording_prefix", False):
            try:
                check = compare(model, trial, read, ref)
                if site == "final" and getattr(model, "wording_pack_final", False):
                    if check["enabled"]:
                        check["joint_projection"] = True
                    else:
                        model.wording_pack_final = False
                        check = dict(compare(model, trial, read, ref), rejected_joint_projection=check)
            except (ImportError, AttributeError, TypeError, RuntimeError, ValueError, AssertionError) as exc:
                # The original replay remains available on machines that lack cache support.
                check = dict(enabled=False, reason=type(exc).__name__)
                print("Prefix check unavailable", site, type(exc).__name__, flush=True)
        checks[site] = check
        print("Replay check", site, check, flush=True)
    return checks[site]["enabled"]


def predictions(model: Any, trial: Trial, read: Readout, ref: Any, checks: Row,
                layers: list[int] | None = None, concat: Callable[..., Any] | None = None) -> Iterator[tuple[int, Row]]:
    """Use a checked shortcut per site, otherwise repeat the original scalar procedure."""
    if layers is None:
        layers = list(SITES[trial.site])
    if prefix_check(model, trial, read, ref, checks) or concat is not None:
        batches = (fast_predictions(model, trial, layers) if concat is None
                   else whole_predictions(model, trial, layers, concat))
        def scores(batch: Any) -> Row:
            return {key: value(read, ref, batch[i]) for i, key in enumerate(SOURCES)}

        if trial.site == "final" and concat is None and getattr(model, "wording_pack_final", False):
            # Reduce each frame before the next one to avoid holding a full vocabulary for all frames.
            measured = [(layer, scores(batch)) for layer, batch in batches]
            yield from measured
        else:
            for layer, batch in batches:
                yield layer, scores(batch)
    else:
        for layer in layers:
            yield layer, {key: value(read, ref, trial.individual(model, layer, i))
                          for i, key in enumerate(SOURCES)}


def check_projection(model: Any, trial: Trial, read: Readout, count: int, concat: Callable[..., Any]) -> Row:
    """Test only the last scoring operation, at the exact batch size to be used."""
    layers = (0, 12, SITES[trial.site][-1])
    ends = [trial.last_state(model, layer, i) for i, layer in enumerate(layers)]
    start = time.perf_counter()
    singles = [finish(model, x) for x in ends]
    individual_seconds = time.perf_counter() - start
    start = time.perf_counter()
    batch = project(model, concat(ends * count))
    batch_seconds = time.perf_counter() - start
    ref = trial.sources[0].logp
    checks = []
    for i, expected in enumerate(singles):
        copies = batch[i::len(SOURCES)]
        error = (copies.exp() - expected.exp()).abs().max().item()
        delta = max(abs(value(read, ref, actual) - value(read, ref, expected)) for actual in copies)
        checks.append(dict(layer=layers[i], donor=SOURCES[i], probability_error=error, readout_error=delta))
    valid = all(max(c["probability_error"], c["readout_error"]) <= 1e-4 for c in checks)
    return dict(enabled=valid and batch_seconds < individual_seconds * count, checks=checks,
                batch_seconds=batch_seconds, individual_seconds=individual_seconds, size=len(batch))


def by_layer(model: Any, trials: list[Trial], read: Readout, checks: Row,
             concat: Callable[..., Any] | None, selected: set[int] | None = None) -> Iterator[tuple[int, int, Row]]:
    """Run a whole layer across frames before the next one, preserving independent donor runs."""
    first = trials[0]
    layers = [i for i in SITES[first.site] if selected is None or i in selected]
    if first.site == "final":
        layers.reverse()  # Later interventions leave fewer blocks to run.
    prefix = prefix_check(model, first, read, first.sources[0].logp, checks)
    whole = None
    if (not prefix and concat is not None and getattr(model, "wording_resume", False)
            and getattr(model, "wording_last_only", False)):
        try:
            check = compare(model, first, read, first.sources[0].logp, concat)
            check["enabled"] &= check["batch_seconds"] < len(SOURCES) * check["individual_seconds"]
        except (AttributeError, TypeError, RuntimeError, ValueError, AssertionError) as exc:
            check = dict(enabled=False, reason=type(exc).__name__)
        checks[first.site]["whole_prompt"] = check
        print("Whole prompt check", first.site, check, flush=True)
        if check["enabled"]:
            whole = concat
        else:
            yield from score_by_layer(model, trials, read, checks, layers, concat)
            return
    if first.site != "final" and concat is not None and (prefix or whole) and len(trials) == COUNT:
        def ends(trial: Trial, steps: list[int]) -> Iterator[tuple[int, Any]]:
            if prefix:
                return fast_predictions(model, trial, steps, last_only=True)
            return whole_predictions(model, trial, steps, concat, last_only=True)

        try:
            check = check_joint_scores(model, first, read, len(trials), ends, concat)
        except (AttributeError, TypeError, RuntimeError, ValueError, AssertionError) as exc:
            check = dict(enabled=False, reason=type(exc).__name__)
        checks[first.site]["joint_scores"] = check
        print("Joint score check", first.site, check, flush=True)
        if check["enabled"]:
            states = [ends(t, layers) for t in trials]
            for layer in layers:
                step = [next(stream) for stream in states]
                if any(i != layer for i, _ in step):
                    raise ValueError("Incomplete layer for joint scoring")
                logp = project(model, concat([x for _, x in step]))
                yield from scored_rows(trials, read, layer, logp)
            return
    streams = [predictions(model, trial, read, trial.sources[0].logp, checks, layers, whole) for trial in trials]
    for layer in layers:
        for j, stream in enumerate(streams):
            measured, values = next(stream)
            if measured != layer:
                raise ValueError("Mismatched layer order")
            yield j, layer, values


def score_by_layer(model: Any, trials: list[Trial], read: Readout, checks: Row, layers: list[int],
                   concat: Callable[..., Any]) -> Iterator[tuple[int, int, Row]]:
    """On a failed transformer batch check, try sharing only the final scoring operation."""
    first = trials[0]
    try:
        projection = check_projection(model, first, read, len(trials), concat)
    except (AttributeError, TypeError, RuntimeError, ValueError, AssertionError) as exc:
        projection = dict(enabled=False, reason=type(exc).__name__)
    checks[first.site]["projection_only"] = projection
    print("Projection check", first.site, projection, flush=True)
    for layer in layers:
        if projection["enabled"]:
            ends = [trial.last_state(model, layer, i) for trial in trials for i in range(len(SOURCES))]
            logp = project(model, concat(ends))
            yield from scored_rows(trials, read, layer, logp)
        else:
            for j, trial in enumerate(trials):
                ref = trial.sources[0].logp
                yield j, layer, {key: value(read, ref, trial.individual(model, layer, i))
                                 for i, key in enumerate(SOURCES)}


def scored_rows(trials: list[Trial], read: Readout, layer: int, logp: Any) -> Iterator[tuple[int, int, Row]]:
    for j, trial in enumerate(trials):
        ref = trial.sources[0].logp
        start = j * len(SOURCES)
        yield j, layer, {key: value(read, ref, logp[start + i]) for i, key in enumerate(SOURCES)}


def check_joint_scores(model: Any, first: Trial, read: Readout, count: int,
                       ends: Callable[..., Any], concat: Callable[..., Any]) -> Row:
    """Check the complete path with the same scoring width used for all frames."""
    layers = [0, 12, SITES[first.site][-1]]
    separate = joint = 0.0
    checks = []
    ref = first.sources[0].logp
    for i, (layer, state) in enumerate(ends(first, layers)):
        expected = first.individual(model, layer, i)
        start = time.perf_counter()
        per_frame = project(model, state)
        separate += time.perf_counter() - start
        start = time.perf_counter()
        batch = project(model, concat([state] * count))
        joint += time.perf_counter() - start
        # Check every row against separate scoring. Also compare the planned
        # donor to its fully individual prediction, including the block replay.
        error = delta = 0.0
        for j in range(len(SOURCES)):
            copies = batch[j::len(SOURCES)]
            for reference in ([per_frame[j], expected] if j == i else [per_frame[j]]):
                error = max(error, (copies.exp() - reference.exp()).abs().max().item())
                target = value(read, ref, reference)
                delta = max(delta, max(abs(value(read, ref, actual) - target) for actual in copies))
        checks.append(dict(layer=layer, donor=SOURCES[i], probability_error=error, readout_error=delta))
    valid = ([r["layer"] for r in checks] == layers
             and all(max(r["probability_error"], r["readout_error"]) <= 1e-4 for r in checks))
    return dict(enabled=valid and joint < count * separate, checks=checks, batch_seconds=joint,
                per_frame_seconds=separate, size=count * len(SOURCES))
