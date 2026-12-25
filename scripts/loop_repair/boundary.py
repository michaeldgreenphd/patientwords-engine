"""Compare equivalent interventions at the exploratory pass boundary and output controls."""

from __future__ import annotations

from collections.abc import Iterable
from statistics import median

from . import Row
from .design import SEND
from .effects import ARMS

SOURCES = tuple(a for a in ARMS if a != "random")


def delta(a: float | None, b: float | None) -> float | None:
    return a - b if a is not None and b is not None else None


def compare(entries: list[Row]) -> list[Row]:
    table = {(r["pair"], r["endpoint"], r["setting"]): r for r in entries}
    if len(table) != len(entries):
        raise ValueError("Duplicate comparison")
    rows = []
    for bank in entries:
        if bank["component"] != "bank":
            continue
        pair, endpoint = bank["pair"], bank["endpoint"]
        receives = bank["passes"]
        sends = SEND[receives]
        position, direction = bank["position"], bank["direction"]
        suffix = f".17.{sends}.{position}.{direction}"
        joint, active, blocks = [table[pair, endpoint, c+suffix] for c in ("both", "active", "blocks")]
        same_group = len({r["group"] for r in (bank, joint, active, blocks)}) == 1
        same_original = all(joint.get(key) == val for key, val in bank.items() if key.startswith("base_"))
        item = dict(pair=pair, endpoint=endpoint, position=position, direction=direction,
                    same_group=same_group, same_original=same_original,
                    sends=sends, receives=receives, bank_setting=bank["setting"], joint_setting=joint["setting"],
                    bank_group=bank["group"], joint_group=joint["group"],
                    active_group=active["group"], blocks_group=blocks["group"])
        for arm in ARMS:
            maximum = bank.get(arm+"_peer_max_abs")
            if maximum is not None and (not same_group or not same_original):
                raise ValueError("Paired boundaries require common baselines")
            item[arm+"_peer_max_abs"] = maximum
        for arm in SOURCES:
            a, b = active[arm+"_gain"], blocks[arm+"_gain"]
            record = dict(same_first=bank[arm+"_first_id"] == joint[arm+"_first_id"],
                          L_difference=delta(bank[arm+"_L"], joint[arm+"_L"]),
                          gain_difference=delta(bank[arm+"_gain"], joint[arm+"_gain"]),
                          first_entry_gain=b, second_entry_gain=a, joint_gain=joint[arm+"_gain"],
                          bank_gain=bank[arm+"_gain"], first_entry_share=blocks[arm+"_share"],
                          second_entry_share=active[arm+"_share"], joint_share=joint[arm+"_share"],
                          bank_share=bank[arm+"_share"], interaction=delta(delta(joint[arm+"_gain"], a), b))
            item.update({arm+"_"+k: v for k, v in record.items()})
        rows.append(item)
    return rows


def equivalent(values: Iterable[float | None]) -> Row:
    items = list(values)
    known = [abs(x) for x in items if x is not None]
    return dict(n=len(items), observed=len(known), exact=known.count(0.0), tolerance=1e-5,
                within_tolerance=sum(x <= 1e-5 for x in known), max_error=max(known, default=None))


def fact_check(entries: list[Row], matched: list[Row]) -> Row:
    """Compare the two outgoing entries on the same facts. Distinct batches can drift."""
    settings: dict[str, list[Row]] = {}
    for r in entries:
        settings.setdefault(r["setting"], []).append(r)
    stats = {}
    facts = {r["pair"] for r in entries}
    for setting, cases in settings.items():
        if len(cases) != len(facts) or {r["pair"] for r in cases} != facts:
            raise ValueError("Unpaired ordinary fact")
        valid = [r for r in cases if r["gap"] is not None and r["gap"] > 0]
        if any(r[a+"_share"] is None for a in ARMS for r in valid):
            raise ValueError("Missing ordinary control")
        stats[setting] = dict(n=len(cases), positive_gap=len(valid),
                              measured_ids=sorted(r["pair"] for r in valid),
                              beats_all=sum(r["beats_all"] is True for r in valid),
                              switches={a: sum(r[a+"_target_switch"] for r in cases) for a in ARMS},
                              median_share={a: median(r[a+"_share"] for r in valid) if valid else None for a in ARMS})
    at_exit = {}
    for position in ("phrase", "last"):
        for receive, send in SEND.items():
            items = [r for r in matched if r["position"] == position and r["receives"] == receive]
            if len(items) != len(facts) or {r["pair"] for r in items} != facts:
                raise ValueError("Incomplete ordinary boundary")
            valid = [r for r in items if all(r["donor_"+t+"_share"] is not None
                     for t in ("first_entry", "second_entry", "bank", "joint"))]
            contrasts = {r["pair"]: r["donor_first_entry_share"] - r["donor_second_entry_share"] for r in valid}
            at_exit[f"{position}/{send}"] = dict(
                position=position, sends=send, receives=receive, n=len(items), comparable=len(valid),
                bank_joint_same_original=sum(r["same_original"] for r in items),
                bank_joint_same_first=sum(r["donor_same_first"] for r in items),
                bank_joint_same_first_and_odds=sum(r["donor_same_first"] and r["donor_L_difference"] == 0
                                                   for r in valid),
                first_minus_second=contrasts, first_larger=sum(v > 1e-5 for v in contrasts.values()),
                second_larger=sum(v < -1e-5 for v in contrasts.values()),
                median_difference=median(contrasts.values()) if contrasts else None)
    return dict(by_setting=stats, at_exit=at_exit,
                note="Separate ordinary-fact batches. First minus second compares the share closed by the "
                     "finished-block copy to the active-only copy at the same position and layer-17 exit. "
                     "Require four positive gaps. Differences within 0.00001 are ties. Pass 3 has no outgoing bank.")


def closing(entries: list[Row]) -> Row:
    """At the closing layer there is no further mixing between token locations."""
    last = [r for r in entries if r["endpoint"] == "listed" and r["layer"] == 23]
    phrase = [r for r in last if r["position"] == "phrase"]
    end = [r for r in last if r["position"] == "last" and r["component"] == "both"]
    exact = 0
    errors = []
    for r in end:
        forward = r["direction"] == "forward"
        roles = dict(unrelated="unrelated", different="different",
                     donor="medical" if forward else "everyday", self="everyday" if forward else "medical")
        for arm, role in roles.items():
            exact += int(r[arm+"_first_id"] == r["base_"+role+"_first_id"])
            errors.append(delta(r[arm+"_L"], r["base_"+role+"_L"]))
    return dict(phrase_logits=equivalent(r[a+"_max_abs"] for r in phrase for a in ARMS),
                complete_at_end_logits=equivalent(r.get(a+"_peer_max_abs") for r in end for a in SOURCES),
                complete_at_end_first_id=exact, complete_at_end_log_odds=equivalent(errors))


def analyze(entries: list[Row]) -> tuple[Row, list[Row]]:
    rows = compare(entries)
    if not rows:
        raise ValueError("No bank tests")
    matching = sum(r[a+"_same_first"] for r in rows for a in SOURCES)
    logits = equivalent(r[a+"_L_difference"] for r in rows for a in SOURCES)
    gains = equivalent(r[a+"_gain_difference"] for r in rows for a in SOURCES)
    paired = equivalent(r[a+"_peer_max_abs"] for r in rows for a in ARMS)
    return dict(boundaries=len(rows), deterministic_arms=SOURCES, identical_first_id=matching,
                same_group=sum(r["same_group"] for r in rows), same_original=sum(r["same_original"] for r in rows),
                bank_minus_joint_logits=paired,
                bank_minus_joint_L=logits, bank_minus_joint_gain=gains, output_checks=closing(entries),
                note="The first entry comes from the finished block ending at 11 and the second from the "
                     "active state after 17. Compare bank reads to the preceding joint write. "
                     "Interactions use gains in natural log odds. Paired full-logit checks include the random "
                     "arm because it shares the permutation. Other checks use the four deterministic arms."), rows
