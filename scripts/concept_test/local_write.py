"""Exploratory one-coordinate nonmedical check, added after Stage 1. Never changes calibration."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from typing import Any

from scripts.wording_examples.lens import Lens
from scripts.wording_examples.models import Model

from . import DATA, Row, read
from .geometry import step
from .runtime import basis, best, checked_token, forward, self_check, vectors

LABEL = "added after Stage 1"
VERSIONS = ("plain", "protected")


def hook(position: int, donor: Any, unit: Any, answers: Any, strength: float, log: Row) -> Callable[[Any], Any]:
    """Two independent histories. Use only the new-idea direction and only the original token."""
    def write(state: Any) -> Any:
        if state.size(0) != len(VERSIONS):
            raise ValueError("Unexpected local write batch")
        out = state.clone()
        for index, name in enumerate(VERSIONS):
            x = state[index:index+1, [position], :].double()
            q = answers if name == "protected" else None
            raw, change = step(x, donor, unit, False, strength, q)
            out[index, position] += change[0, 0].to(state.dtype)
            current = out[index, position].double()
            overlap = float((change @ answers).abs().max())
            if not current.isfinite().all() or (q is not None and overlap > 1e-7):
                raise ValueError("Non-finite state or failed answer projection")
            log[name] = dict(donor=float(donor[0] @ unit[0]), before=float(x[0, 0] @ unit[0]),
                             after=float(current @ unit[0]), norm=float(change.norm()), raw_norm=float(raw.norm()),
                             max_overlap=overlap, actual_overlap=float(((current - x[0, 0]) @ answers).abs().max()))
        return out
    return write


def point(model: Model, lp: Any, old: int, new: int) -> Row:
    return dict(first=best(model, lp), old_p=math.exp(float(lp[old])), new_p=math.exp(float(lp[new])),
                margin=float(lp[new]) - float(lp[old]))


def run(model: Model, lens: Lens, ids: list[str], setting: Row) -> Iterator[Row]:
    prompts = read(DATA / "calibration.json")["prompts"]
    layers = setting["layers"]
    for uid in ids:
        text, initial, target, old, new = prompts[int(uid) - 1]
        tokens = [checked_token(model, t) for t in (initial, target, old, new)]
        donor = text.replace(initial, target, 1)
        if text.count(initial) != 1 or len(set(tokens)) != 4:
            raise ValueError("Unclear calibration boundary")
        base, other = model.ids(text), model.ids(donor)
        before_ids, donor_ids = base[0].tolist(), other[0].tolist()
        position, = [i for i, (a, b) in enumerate(zip(before_ids, donor_ids, strict=True)) if a != b]
        if [before_ids[position], donor_ids[position]] != tokens[:2]:
            raise ValueError("Donor differs outside the idea token")
        source_states, source_lp = model.states(base)
        donor_states, donor_lp = model.states(other)
        checks = {}
        for key, input_ids, states, lp in (("original", base, source_states, source_lp),
                                           ("donor", other, donor_states, donor_lp)):
            checks[key] = self_check(model, dict(ids=input_ids, states=states, logp=lp), layers, [position])
        hooks, log = {}, {}
        for i in layers:
            directions = vectors(lens, i, tokens[1:]).double()
            unit = directions[:1] / directions[0].norm()
            q = basis(directions[1:])
            alpha = 1.0 if i == layers[-1] else setting["strength"]
            log[i] = {}
            hooks[i] = hook(position, donor_states[i, [position]].double(), unit, q, alpha, log[i])
        written = forward(model, base, hooks, len(VERSIONS))
        predictions = dict(original=source_lp, donor=donor_lp, **dict(zip(VERSIONS, written, strict=True)))
        yield dict(id=uid, timing=LABEL, text=text, donor=donor, token_ids=tokens, input_ids=before_ids,
                   donor_ids=donor_ids, position=position, self_max_error=checks, steps=log,
                   outcomes={k: point(model, v, *tokens[2:]) for k, v in predictions.items()})


def score(row: Row, version: str) -> Row:
    outcomes = row["outcomes"]
    source, donor, edit = (outcomes[k] for k in ("original", "donor", version))
    old, new = row["token_ids"][-2:]
    gap = donor["margin"] - source["margin"]
    change = edit["margin"] - source["margin"]
    changed = edit["first"]["id"] != source["first"]["id"]
    new_first = edit["first"]["id"] == new
    original_correct = source["first"]["id"] == old
    return dict(gap=gap, change=change, share=change / gap if gap > 0 else None, any_change=changed,
                changed_to_desired=changed and new_first, expected_to_desired=original_correct and new_first,
                original_correct=original_correct, donor_correct=donor["first"]["id"] == new, new_first=new_first)


def counts(rows: list[Row]) -> Row:
    from statistics import fmean, median

    valid = [r for r in rows if r["gap"] > 0]
    values = [r["share"] for r in valid]
    known = [r for r in rows if r["original_correct"] and r["donor_correct"]]
    return dict(n=len(rows), positive_gaps=len(valid), mean_share=fmean(values) if valid else None,
                median_share=median(values) if valid else None,
                pooled_share=sum(r["change"] for r in valid) / sum(r["gap"] for r in valid) if valid else None,
                both_text_answers_correct=len(known),
                switches_when_both_correct=sum(r["expected_to_desired"] for r in known),
                **{k: sum(r[k] for r in rows) for k in ("any_change", "changed_to_desired", "expected_to_desired",
                                                       "original_correct", "donor_correct", "new_first")})


def check_row(row: Row, prior: Row, prompt: list[str], layers: list[int]) -> None:
    text, initial, target, _, _ = prompt
    before, after, pos = row["input_ids"], row["donor_ids"], row["position"]
    if (row["timing"] != LABEL or row["text"] != text or row["donor"] != text.replace(initial, target, 1)
            or row["token_ids"] != prior["token_ids"] or [before[pos], after[pos]] != row["token_ids"][:2]
            or [j for j, (a, b) in enumerate(zip(before, after, strict=True)) if a != b] != [pos]
            or max(row["self_max_error"].values()) > 1e-5 or [int(k) for k in row["steps"]] != layers
            or row["outcomes"]["original"]["first"]["id"] != prior["clean"]["id"]):
        raise ValueError("Changed calibration prompt or settings")
    for step_log in row["steps"].values():
        if step_log["protected"]["max_overlap"] > 1e-7:
            raise ValueError("Failed answer protection")
    last = row["steps"][str(layers[-1])]["plain"]
    if not math.isclose(last["after"], last["donor"], rel_tol=1e-5, abs_tol=1e-3):
        raise ValueError("Plain endpoint differs from donor")
    for point_data in row["outcomes"].values():
        if not math.isclose(math.log(point_data["new_p"] / point_data["old_p"]), point_data["margin"],
                            abs_tol=1e-10):
            raise ValueError("Inconsistent log odds")


def analyze() -> tuple[list[Row], Row]:
    from . import MODELS
    from .calibration import checked_lock
    from .records import observations
    from .tables import token

    prompts = read(DATA / "calibration.json")["prompts"]
    lock = checked_lock()["models"]
    expected = [(m, f"{i+1:02d}") for m in MODELS for i in range(len(prompts))]
    found = {}
    for m, source, row in observations("local-write", "calibration"):
        key = m, row["id"]
        if key in found:
            raise ValueError("Duplicate added calibration row")
        found[key] = (source, row)
    if set(expected) != set(found):
        raise ValueError("Missing or unexpected added calibration row")
    table = []
    for model in MODELS:
        prior = read(DATA / lock[model]["path"])["rows"]
        for i, prompt in enumerate(prompts):
            uid = f"{i+1:02d}"
            source, row = found[model, uid]
            layers = lock[model]["chosen"]["layers"]
            check_row(row, prior[i], prompt, layers)
            for version in VERSIONS:
                result = dict(status="exploratory", timing=LABEL, unit="calibration_write", model=model,
                              id=uid, version=version, source=source, prompt=prompt[0], donor_prompt=row["donor"],
                              target=token(prompt[2]), old_answer=token(prompt[3]), new_answer=token(prompt[4]),
                              position=row["position"], **score(row, version))
                for arm in ("original", "donor", version):
                    outcome = row["outcomes"][arm]
                    label = "edited" if arm == version else arm
                    result[label + "_leader"] = token(outcome["first"]["word"])
                    for k in ("margin", "old_p", "new_p"):
                        result[f"{label}_{k}"] = outcome[k]
                table.append(result)
    models = {m: {v: counts([r for r in table if r["model"] == m and r["version"] == v])
                  for v in VERSIONS} for m in MODELS}
    return table, dict(status="exploratory", timing=LABEL, table="calibration_write.csv", rows=len(table),
                       models=models, all_models={v: counts([r for r in table if r["version"] == v])
                                                  for v in VERSIONS})
