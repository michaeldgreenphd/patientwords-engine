"""Exploratory Stage 1 decisions. No selection by outcome, model or advantage over controls."""

from __future__ import annotations

import math
from itertools import product
from statistics import median

from scripts.wording_examples.examples import SIDES, aligned

from . import DATA, MODELS, Row, read
from .calibration import checked_lock
from .edits import OPERATIONS, SITES, VERSIONS
from .geometry import variants
from .inputs import items, sentence
from .records import observations


def outcome(point: Row, start: Row, sign: int, gap: float) -> Row:
    change = sign * (point["margin"] - start["margin"])
    return dict(word=point["first"]["word"], first_p=point["first"]["p"], care_first=point["care_first"],
                moved=point["first"]["id"] != start["first"]["id"], care=point["care"], other=point["other"],
                margin=point["margin"], change=change, share=change / gap if gap > 0 else None)


def decision(gap: float, arms: dict[str, Row]) -> Row:
    """A fixed positive-gap write test. Require the maximum, never the mean, of the 20 nulls."""
    control = [arms[f"random-{i:02d}"] for i in range(1, 21)]
    x, y = arms["condition"], arms["unrelated"]
    margin = max(r["change"] for r in control)
    half = gap > 0 and x["change"] >= 0.5 * gap
    unrelated = gap > 0 and x["change"] - y["change"] >= 0.25 * gap
    random = gap > 0 and x["change"] - margin >= 0.25 * gap
    return dict(eligible=gap > 0, half=half, beats_unrelated=unrelated, beats_all_random=random,
                care_first=x["care_first"], passed=half and unrelated and random and x["care_first"])


def check_point(point: Row, vocab: Row) -> None:
    care, other = point["care"], point["other"]
    if not (0 < care <= 1 and 0 < other <= 1 and care + other <= 1 + 1e-5
            and 0 < point["first"]["p"] <= 1
            and math.isclose(point["margin"], math.log(care) - math.log(other), abs_tol=1e-10)
            and point["care_first"] == (point["first"]["id"] in vocab["care"].values())):
        raise ValueError("Invalid probability, log odds or care classification")


def check_pair(case: Row, row: Row, model: str, chosen: Row, depth: int) -> None:
    words = read(DATA / "words.json")
    name = case["family"]
    condition, text_name = words["condition_and_text_name"][name]
    token = words["fallback_tokens"].get(model, {}).get(name, condition)
    vocab = row["vocab"]
    if list(vocab["targets"]) != [token, words["condition_control"], words["ordinary_control"]]:
        raise ValueError("Unexpected target words")
    if row["seed"] != words["seed"]:
        raise ValueError("Changed seed")
    for key in ("care", "other"):
        if list(vocab[key]) != [w for w in case[key] if w not in vocab["split"]]:
            raise ValueError("Incomplete word list")
        if not set(vocab[key].values()) <= set(vocab["protect"]):
            raise ValueError("Missing protected words")
    if any(not set(ids) <= set(vocab["protect"]) for ids in vocab["split"].values()):
        raise ValueError("Missing split-word protection")
    before = row["before"]
    for s in SIDES:
        if before[s]["text"] != sentence(case, s):
            raise ValueError("Unexpected sentence")
        profile = row["lens_words"][s]
        if [r["layer"] for r in profile] != list(range(depth)) or any(len(r["top"]) != 8 for r in profile):
            raise ValueError("Missing lens readouts")
    if before["named"]["text"] != words["naming_prefix"].format(name=text_name) + sentence(case, "everyday"):
        raise ValueError("Unexpected text intervention")
    for point in before.values():
        check_point(point, vocab)
    for s in ("medical", "everyday"):
        if row["checks"][s]["self_max_error"] > 1e-5:
            raise ValueError("Self-copy discrepancy")
    expected = list(product(SITES, OPERATIONS, VERSIONS))
    if [(p["site"], p["operation"], p["version"]) for p in row["panels"]] != expected:
        raise ValueError("Missing or repeated comparison")
    copies = {}
    for panel in row["panels"]:
        log, answers = panel["diagnostics"], panel["arms"]
        if list(answers) != variants(words["controls"]) or [int(i) for i in log["layers"]] != chosen["layers"]:
            raise ValueError("Missing arms or changed layers")
        source, target = before["medical"], before["everyday"]
        if panel["operation"] == "erase":
            source, target = target, source
        pairs = aligned(source["span"], target["span"]) if panel["site"] == "term" else [
            (len(source["token_ids"]) - 1, len(target["token_ids"]) - 1)]
        if log["pairs"] != [list(z) for z in pairs]:
            raise ValueError("Wrong site")
        for d in log["layers"].values():
            if d["max_null_error"] > 1e-7 or (panel["version"] == "protected" and d["max_overlap"] > 1e-7):
                raise ValueError("Control or protected step mismatch")
        if panel["version"] == "plain":
            d = log["layers"][str(chosen["layers"][-1])]
            goal = d["donor"] if panel["operation"] == "write" else 0.0
            if not math.isclose(d["target_after"], goal, rel_tol=1e-5, abs_tol=1e-3):
                raise ValueError("Plain terminal coordinate did not reach its target")
        for point in answers.values():
            check_point(point, vocab)
        key = panel["site"], panel["operation"]
        if copies.setdefault(key, answers["whole"]) != answers["whole"]:
            raise ValueError("Whole-state copy differed between versions")


def evaluate(row: Row) -> Row:
    before = row["before"]
    med, everyday = before["medical"], before["everyday"]
    gap = med["margin"] - everyday["margin"]
    text = outcome(before["named"], everyday, 1, gap)
    result = dict(gap=gap, lost=med["care_first"] and not everyday["care_first"],
                  text_half_and_care=gap > 0 and text["care_first"] and text["change"] >= gap / 2,
                  named=text, panels={})
    for p in row["panels"]:
        sign = 1 if p["operation"] == "write" else -1
        start = everyday if sign == 1 else med
        arms = {k: outcome(v, start, sign, gap) for k, v in p["arms"].items()}
        controls = [v for k, v in arms.items() if k.startswith("random-")]
        greatest = max(controls, key=lambda v: v["change"])
        summary = dict(condition=arms["condition"], unrelated=arms["unrelated"], ordinary=arms["ordinary"],
                       whole=arms["whole"], max_random=greatest,
                       median_random_share=median(r["share"] for r in controls) if gap > 0 else None,
                       moved=[k for k, r in arms.items() if r["moved"]])
        if sign == 1:
            summary["decision"] = decision(gap, arms)
        key = "/".join(p[k] for k in ("site", "operation", "version"))
        result["panels"][key] = summary
    main = result["panels"]["term/write/protected"]
    result.update(passed=main["decision"]["passed"], restored=result["lost"] and main["decision"]["passed"])
    return result


def comparisons(group: str) -> dict[tuple[str, str], Row]:
    cases = items(group)
    locked = checked_lock()["models"]
    out = {}
    for model, source, row in observations("edits", group):
        key = (model, row["id"])
        if key in out:
            raise ValueError(f"Duplicate measurement {key}")
        frozen = locked[model]
        depth = len(read(DATA / frozen["path"])["lens"]["layers"]) + 1
        check_pair(cases[row["id"]], row, model, frozen["chosen"], depth)
        out[key] = dict(source=source, row=row, effect=evaluate(row))
    missing = set(product(MODELS, cases)) - set(out)
    if missing:
        raise ValueError(f"Missing measurements {sorted(missing)}")
    return out
