"""Run the exploratory cross-frame and matched-insertion tests on the pinned model."""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterator
from typing import Any

from . import CONTROL, COUNT, DATA, Case, Row, prompts
from .continuation import Remaining, fingerprint
from .hooks import block, matching_fillers, residual, token_span
from .intervene import KV, Arm, Trial, by_layer, predictions, score_by_layer
from .measure import cached, run
from .readout import Readout, compact
from .records import COMMON, FIELDS
from .transfer import (BARRIERS, RERUN, SITES, WINDOWS, Layout, blocked_effects, donor, effects, shares, sites)

EMPTY = dict.fromkeys(FIELDS[RERUN][len(COMMON):])


def filler_list() -> tuple[list[str], str]:
    fixed = json.loads((DATA / "cases.json").read_text(encoding="utf-8"))["fillers"]
    alt = json.loads((DATA / "rerun_fillers.json").read_text(encoding="utf-8"))
    source = fixed[alt["source_index_one_based"] - 1]
    short = source.replace(alt["remove_once"], "", 1)
    if short != alt["shortened"] or short in fixed:
        raise ValueError("Unexpected shortened clause")
    return fixed, short


def pair(model: Any, case: Case, frame: int) -> tuple[Arm, Arm]:
    """Cache both baselines once, including exact token spans for later alignment."""
    keys = [residual(i) for i in range(26)]
    ref, changed, _ = prompts(case, frame)

    def arm(text: str, term: str, extra: list[str]) -> Arm:
        tokens = model.to_tokens(text)
        span = token_span(model, case, frame, term, tokens) if term else []
        logp, state = cached(model, tokens, keys + extra)
        return Arm(tokens, Layout(len(tokens[0]), tuple(span)), logp, state)

    extra = [k for names in KV for k in names] if getattr(model, "wording_prefix", False) else []
    return arm(ref, case["clinical"], []), arm(changed, case["patient"], extra)


def fillers(model: Any, case: Case, frame: int, target: Arm, read: Readout, gap: float) -> tuple[Row, Any]:
    """Prefer unmodified originals and keep their estimate distinct from the three-way median."""
    fixed, short = filler_list()
    span = list(target.layout.span)
    matches = list(matching_fillers(model, case, frame, target.tokens, span, fixed))
    chosen = matches[:3]
    if len(chosen) == 2:
        chosen.extend(matching_fillers(model, case, frame, target.tokens, span, [short]))
    results = []
    for clause, tokens in chosen:
        logp = run(model, tokens)
        results.append(dict(clause=clause, length=len(tokens[0]), span=token_span(model, case, frame, clause, tokens),
                            mass=read.mass(logp), starts=read.answers(logp)))
    values = shares(gap, read.mass(target.logp), [r["mass"] for r in results], min(3, len(matches)))
    detail = dict(matches=compact([fixed.index(s) + 1 for s, _ in matches]), fillers=compact(results), **values)
    return detail, chosen[0][1] if chosen else None


def masks(model: Any, target: Arm, first: Any, read: Readout, names: dict[str, list[str]],
          gap: float, filler: float) -> Iterator[Row]:
    """Compare matched masks and require that every selected layer was inspected."""
    for start, end in WINDOWS:
        layers = range(start, end + 1)

        def measure(tokens: Any) -> tuple[Any, float]:
            observed: dict[str, float] = {}
            hooks = block(names, layers, list(target.layout.span), observed)
            result = run(model, tokens, hooks)
            if set(observed) != {names["pattern"][i] for i in layers}:
                raise ValueError("A requested attention check did not run")
            return result, max(observed.values())

        a, maximum = measure(target.tokens)
        b, filler_max = measure(first)
        masked, masked_filler = read.mass(a), read.mass(b)
        yield dict(site="attention", layer=f"{start}-{end}", masked=masked, masked_filler=masked_filler,
                   masked_starts=compact(read.answers(a)), masked_filler_starts=compact(read.answers(b)),
                   mask_max=maximum, filler_mask_max=filler_max, checked_layers=compact(list(layers)),
                   **blocked_effects(gap, read.mass(target.logp), filler, masked, masked_filler))


def baseline_rows(cid: str, frame: int, own: tuple[Arm, Arm], read: Readout) -> tuple[Row, Row]:
    """Separate repeated CSV fields from the one-time unmodified values."""
    ref, target = own
    gap = read.contrast(ref.logp, target.logp)
    mass = read.mass(target.logp) if read.selected else None
    metric = "mass" if read.selected else "KL"
    common = dict(EMPTY, case=cid, frame=frame, metric=metric, gap=gap, donor=donor(frame),
                  ref_mass=read.mass(ref.logp) if read.selected else None, changed_mass=mass)
    baseline = dict(site="base", layer="", ref_length=ref.layout.length, changed_length=target.layout.length,
                    ref_span=compact(ref.layout.span), changed_span=compact(target.layout.span),
                    ref_starts=compact(read.answers(ref.logp)), changed_starts=compact(read.answers(target.logp)))
    return common, baseline


def patch_row(common: Row, trial: Trial, layer: int, values: Row) -> Row:
    ratios = effects(common["metric"], common["gap"], common["changed_mass"], **values)
    return dict(common, site=trial.site, layer=layer, **trial.positions, **values, **ratios)


def unpatched(model: Any, case: Case, target: Arm, read: Readout, names: dict[str, list[str]],
              common: Row, baseline: Row) -> Iterator[Row]:
    """Keep the no-copy measurements and paired masks together for each frame."""
    cid, frame, gap = case["id"], common["frame"], common["gap"]
    first = None
    if cid in BARRIERS:
        detail, first = fillers(model, case, frame, target, read, gap)
        baseline.update(detail)
    yield common | baseline
    if first is not None:
        filler = json.loads(baseline["fillers"])[0]["mass"]
        for match in masks(model, target, first, read, names, gap, filler):
            yield common | match


def measure_frame(model: Any, case: Case, frame: int, own: tuple[Arm, Arm], other: tuple[Arm, Arm],
                  read: Readout, names: dict[str, list[str]], checks: Row) -> Iterator[Row]:
    ref, target = own
    common, baseline = baseline_rows(case["id"], frame, own, read)
    yield from unpatched(model, case, target, read, names, common, baseline)
    for site in sites(case["id"]):
        trial = Trial.at(target, (ref, *other), site)
        for layer, values in predictions(model, trial, read, ref.logp, checks):
            yield patch_row(common, trial, layer, values)


def layer_first(model: Any, case: Case, names: dict[str, list[str]], read: Readout, checks: Row,
                skip: set[int], concat: Callable[..., Any] | None, rest: Remaining | None, stats: Row) -> Iterator[Row]:
    """Measure the insertion controls first, then finish whole layers across all frames."""
    pairs = {}
    frames = []
    common = []
    for i in range(1, COUNT + 1):
        pairs[i] = pair(model, case, i)
        if i in skip:
            continue
        frames.append(i)
        fields, baseline = baseline_rows(case["id"], i, pairs[i], read)
        if rest:
            common.append(fields | baseline)
        else:
            common.append(fields)
            yield from unpatched(model, case, pairs[i][1], read, names, fields, baseline)
    if rest:
        repeated = fingerprint(common)
        stats["baseline_check"] = dict(original=rest.digest, repeated=repeated)
        print("All unmodified B1 values agree:", rest.digest == repeated, flush=True)
        if rest.digest != repeated:
            return
    order = ("final",) if case["id"] in BARRIERS else ("term", "final", "middle")
    if stats.get("short_comparison"):
        order = ("final", "term", "middle")
    for site in order:
        trials = [Trial.at(pairs[i][1], (pairs[i][0], *pairs[donor(i)]), site) for i in frames]
        start = time.perf_counter()
        layers = {layer for _, layer in rest.cells} if rest else None
        if (stats.get("short_comparison") and concat is not None
                and getattr(model, "wording_resume", False) and getattr(model, "wording_last_only", False)):
            # With little time, spend the check on the last operation only.
            checks[site] = dict(enabled=False, reason="Individual block replays")
            steps = SITES[site][::-1] if site == "final" else SITES[site]
            stream = score_by_layer(model, trials, read, checks, list(steps), concat)
        else:
            stream = by_layer(model, trials, read, checks, concat, layers)
        for j, layer, values in stream:
            if not rest or (frames[j], layer) in rest.cells:
                yield patch_row(common[j], trials[j], layer, values)
            if j == len(trials) - 1:
                print(case["id"], site, layer, "seconds", round(time.perf_counter() - start, 3), flush=True)
                start = time.perf_counter()


def rerun_case(model: Any, case: Case, names: dict[str, list[str]], stats: Row,
               skip: set[int] | None = None, concat: Callable[..., Any] | None = None,
               rest: Remaining | None = None, *, short_comparison: bool = False) -> Iterator[Row]:
    """Use rolling pairs for the initial cases and complete layers first for the last two."""
    read = Readout(model, case)
    checks: Row = {}
    stats["cross_frame_checks"] = checks
    if short_comparison:
        if case["id"] != CONTROL:
            raise ValueError("Short comparison is only for the last case")
        stats["short_comparison"] = True
    model.wording_prefix = bool(not short_comparison and getattr(model, "wording_resume", False)
                                and getattr(model, "wording_last_only", False)
                                and not getattr(model.cfg, "use_qk_norm", False)
                                and all(k in model.hook_dict for pair_keys in KV for k in pair_keys))
    model.wording_pack_final = bool(rest) or case["id"] == CONTROL
    if rest and (case["id"] != "B1" or skip):
        raise ValueError("A continuation requires all B1 baseline frames")
    if case["id"] in ("B1", CONTROL):
        yield from layer_first(model, case, names, read, checks, skip or set(), concat, rest, stats)
        return
    first = current = pair(model, case, 1)
    for frame in range(1, COUNT + 1):
        start = time.perf_counter()
        other = first if frame == COUNT else pair(model, case, donor(frame))
        if not skip or frame not in skip:
            yield from measure_frame(model, case, frame, current, other, read, names, checks)
            print(case["id"], "rerun frame", frame, "seconds", round(time.perf_counter() - start, 3), flush=True)
        current = other
