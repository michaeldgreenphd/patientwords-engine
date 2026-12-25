"""Selection never promotes a disputed or reference case to the primary narrower set."""

import pytest

from . import DATA, read
from .bank import unpack
from .clinical import anchors
from .study import extend, pick, resolve


def test_resource_rule_uses_no_writing_results_or_later_minutes() -> None:
    from .request import BUDGET, CHECK, LIMITS, PR_RESERVE
    from .study import resources

    bank = unpack()
    groups = dict(examined=anchors(bank), threshold_controls=[])
    study = resolve(bank, groups, {})
    first, small = "both.5.0.phrase.forward", "active.11.3.phrase.forward"
    rank = dict(tested=[first, small], candidates=[
        dict(setting=first, calibrated=True), dict(setting=small, calibrated=False)])
    high, full = resources(study, rank, [], [60, 120])
    assert high["tested"] == full["selected"] == [first, small]
    detail = high["runner_projection"]
    assert detail["mean_seconds"] == 90 and detail["screen_batches"] == 2
    available = BUDGET - CHECK - LIMITS["park"] - PR_RESERVE
    assert detail["available"] == available
    cost = detail["estimates"][-1]["total"]
    fees = [dict(operation="lens", minutes=available-cost)]
    assert resources(study, rank, fees, [90])[1]["selected"] == [first, small]
    fees[0]["minutes"] += 1
    chosen, plan = resources(study, rank, fees, [90])
    assert chosen["tested"] == plan["selected"] == [first]
    assert chosen["runner_projection"]["held_out_for_cost"] == [small]
    fees.extend([dict(operation="written", minutes=10), dict(operation="park", minutes=1)])
    assert (chosen, plan) == resources(study, rank, fees, [90])
    rank["candidates"][1]["calibrated"] = True
    assert resources(study, rank, fees, [90])[1]["selected"] == [first, small]


def test_primary_and_fallback_denominators() -> None:
    m = dict(x=dict(dangerous=True, restricted=True, meets=True), y=dict(dangerous=True, restricted=None, meets=True),
             z=dict(dangerous=None, restricted=None, meets=False))
    result = pick(m, {"r": dict(meets=True)}, ["x", "a"])
    assert result == dict(original=["x", "y"], restricted=["x"], parallel=["r"], qualifying=["r", "x", "y"],
                          anchors=["x", "a"], examined=["a", "r", "x", "y"], fallback_triggered=True,
                          threshold_controls=[], all_threshold=["x", "y"])
    with pytest.raises(ValueError):
        pick(m, {"x": dict(meets=True)}, [])
    enough = {str(k): m["x"] for k in range(4)}
    assert not pick(enough, {}, [])["fallback_triggered"]
    with pytest.raises(ValueError):
        pick(enough, {"k": dict(meets=True)}, [])


def test_numerical_losses_on_changed_facts_are_examined_but_do_not_select() -> None:
    loss = dict(meets=True, dangerous=True, restricted=True)
    control = dict(meets=True, dangerous=None, restricted=None)
    groups = pick(dict(a=loss, b=control), {}, ["c"])
    assert groups["qualifying"] == groups["restricted"] == ["a"]
    assert groups["threshold_controls"] == ["b"]
    assert groups["all_threshold"] == ["a", "b"]
    assert groups["examined"] == ["a", "b", "c"]
    with pytest.raises(ValueError, match="threshold"):
        pick(dict(b=dict(control, dangerous=False)), {}, [])


def test_anchor_benign_set_fixed_before_writing() -> None:
    bank = unpack()
    groups = pick({}, {}, anchors(bank))
    data = resolve(bank, groups, {})
    assert len(data["cases"]) == 3 and not groups["qualifying"]
    assert all(len(c["safe"]) >= 20 for c in data["cases"].values())
    with pytest.raises(ValueError):
        resolve(bank, groups, {"new": {}})


def test_reuse_parallel_questions_and_change_just_the_cue() -> None:
    bank = unpack()
    suffix = read(DATA / "parallel_frames.json")["tail"]
    qs = dict(one="One." + suffix, two="Two." + suffix)
    level = "today"
    p = dict(pairs=dict(test=["one", "two"]), questions=qs,
             info=dict(a=dict(pair="test", guide="example", level=level, rule="professional", id="A03")))
    extend(bank, dict(plan=p), ["test"])
    pair = bank["pairs"]["test"]
    assert pair["questions"] == list(qs.values())
    assert bank["prompts"][pair["medical"]].startswith("One.")
    assert pair["lexicon"] in bank["lexicons"]
    with pytest.raises(ValueError):
        extend(bank, dict(plan=p), ["test"])


def test_threshold_cases_have_unique_sources_and_benign_recipients() -> None:
    from .study import terms

    bank = unpack()
    found = {k: v for k, v in terms().items() if k in bank["pairs"]}
    loaded = resolve(bank, {"examined": sorted(found)}, found)
    assert "4f7df5f753020d78" in loaded["cases"]
    entry = read(DATA / "safe_more_01.json")
    assert sum(entry["exact_phrase"] in t for t in entry["examples"]) >= 20
    first = read(DATA / "case_offers_01.json")
    assert len(first["terms"]) == 7 and not (terms([]).keys() & first["terms"].keys())
