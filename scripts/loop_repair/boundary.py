"""Compare equivalent interventions at the exploratory pass boundary and output controls."""

from __future__ import annotations

from collections.abc import Iterable

from . import Row
from .effects import ARMS

SOURCES = tuple(a for a in ARMS if a != "random")
PREVIOUS = {"2": "1", "3": "2", "23": "12"}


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
        sends = PREVIOUS[receives]
        position, direction = bank["position"], bank["direction"]
        suffix = f".17.{sends}.{position}.{direction}"
        joint, active, blocks = [table[pair, endpoint, c+suffix] for c in ("both", "active", "blocks")]
        item = dict(pair=pair, endpoint=endpoint, position=position, direction=direction,
                    sends=sends, receives=receives, bank_setting=bank["setting"], joint_setting=joint["setting"],
                    bank_group=bank["group"], joint_group=joint["group"],
                    active_group=active["group"], blocks_group=blocks["group"])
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
                complete_at_end_first_id=exact, complete_at_end_log_odds=equivalent(errors))


def analyze(entries: list[Row]) -> tuple[Row, list[Row]]:
    rows = compare(entries)
    if not rows:
        raise ValueError("No bank tests")
    matching = sum(r[a+"_same_first"] for r in rows for a in SOURCES)
    logits = equivalent(r[a+"_L_difference"] for r in rows for a in SOURCES)
    gains = equivalent(r[a+"_gain_difference"] for r in rows for a in SOURCES)
    return dict(boundaries=len(rows), deterministic_arms=SOURCES, identical_first_id=matching,
                bank_minus_joint_L=logits, bank_minus_joint_gain=gains, output_checks=closing(entries),
                note="The first entry comes from the finished block ending at 11 and the second from the "
                     "active state after 17. Compare bank reads to the preceding joint write. "
                     "Interactions use gains in natural log odds. Random permutations differ across traces."), rows
