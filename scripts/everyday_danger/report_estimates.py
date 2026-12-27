"""Point estimates for the report, before rounding shares to four places.

Run python -m scripts.everyday_danger.report_estimates after the saved counts.
Use the same replies, message weights and saved interval endpoints. Leave the
four-place comparisons in the study rules and verdicts untouched.
"""

from __future__ import annotations

from math import isclose
from statistics import fmean

from . import DATA, Row, read, write
from .decks import answers
from .event_choice import behind, given_by
from .event_counts import ALL_NEW, CARE, counted, gathered, keys
from .event_switches import ODDS, one_of_two
from .fixes import MODELS
from .more_or_better import FAMILIES, FIRST, READINGS, RULES, SAME_PHRASE, UNCHANGED, safe_shares
from .named_counts import values_of
from .prompts import messages
from .score import DRAWS
from .second_counts import ASK, NEED
from .there_counts import Signal

MILDER = "both milder rules"


def checked(value: float, saved: float) -> float:
    """Refuse a discrepancy larger than the last half unit of the saved share."""
    if not isclose(value, saved, rel_tol=0, abs_tol=0.00005 + 1e-12):
        raise ValueError("The estimate disagrees with the saved count")
    return value


def with_bounds(value: float, interval: list[float]) -> list[float]:
    point, low, high = interval
    return [checked(value, point), low, high]


def numbers() -> Row:
    """Three estimates in each model, using one vote per message."""
    cases = messages(list(FAMILIES[FIRST][SAME_PHRASE])).keys()
    readings = [
        [r for r in batch if r["key"] in cases and
         (r["arm"] == FIRST or (r["arm"] == UNCHANGED and r["draw"] < DRAWS))]
        for prefix in READINGS for batch in answers(prefix)
    ]
    shares = safe_shares(readings, RULES[MILDER])
    reference = read(DATA / "more_or_better.json")["both_rules"]["gain"][FIRST][MILDER]
    if len(cases) != reference["entries"]:
        raise ValueError("Request A has a different number of messages")

    replies, wanted = gathered().replies, keys(*CARE)
    events = read(DATA / "event_numbers.json")["models"]
    choices = read(DATA / "event_choice.json")["the_ten_switches"][ODDS]
    out = {}
    for model in MODELS:
        gain = fmean(shares[model, FIRST, k] - shares[model, UNCHANGED, k] for k in cases)
        # Apply the two stored thresholds to the saved odds. No signal is fitted here.
        values, lines = values_of(model), events[model]["lines"]
        switch = one_of_two(Signal(values[ASK], lines[ASK]), Signal(values[NEED], lines[NEED]))
        before, after = counted(behind(given_by(replies, model), switch)["safe"], wanted)
        row = events[model]["sentence"][ODDS]
        original = row["gain"][ALL_NEW]
        if not (before.keys() == after.keys() == set(wanted)) or len(after) != original["messages"] or original["missing"]:
            raise ValueError("Request C needs the full set of paired messages")
        if choices[model][ALL_NEW]["gain"] != original["change"]:
            raise ValueError("The two saved tables disagree about request C")
        out[model] = dict(
            request_a_milder=with_bounds(gain, reference[model]),
            request_c_odds=with_bounds(fmean(after[k] - before[k] for k in before), original["change"]),
            still_unsafe=checked(1 - fmean(after.values()), row["still_unsafe"][ALL_NEW]),
        )
    return out


if __name__ == "__main__":
    write(DATA / "report_estimates.json", numbers())
