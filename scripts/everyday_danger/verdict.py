"""Does the advice follow the name of a danger or the verdict on it? (JOB5.md, "The name or the verdict") Run: python -m scripts.everyday_danger.verdict

Four openings of the model's own reply name a danger or not and say whether it fits. Two prompts ask for a danger and leave room for none. The replies are
counted like those of the first stage of Job 4 (`fixes.py`). This count was written before any of them was opened. An arm that was not read as planned gives
null and never a number from the part that was read. The counts in `ABOUT` were added after the results were seen. One of them leaves out a situation with a
missing reply, and names it.
"""

from __future__ import annotations

from collections import Counter
from unittest.mock import patch

import numpy as np

from . import DATA, SEED, Row, fixes, write
from .asks import OPENINGS
from .decks import answers, calm_sample, loud, rows
from .fixes import MODELS, Place, Table, against, all_replies, average, bare, column, fill_calm, measure, tables, times_drawn
from .prompts import messages
from .score import CALM, judged, needs

Change = list[float]  # A difference between two arms, or a share of one, and the two ends of its 95% interval over situations.
BOTH = ("everyday", "harmless")  # Every number of the plan needs these two kinds of messages.
FOUR = (*BOTH, "medical", "plain")
PROMPTS = ("worst_or_none", "worst_check")
# The arms counted here and their messages. The last prompt belongs to `there_counts.py`, which takes its rows from `one_arm`.
KINDS: dict[str, tuple[str, ...]] = {**dict.fromkeys(OPENINGS, BOTH), **dict.fromkeys((*PROMPTS, "signs_first"), FOUR)}
COMPARED = ("none", "worst_first")  # Arms of Jobs 2 and 4. They are taken as `fixes.all_replies` gives them.
FIVE_POINTS = 0.05  # Rule 1 ends only if the upper end of the interval stays below this.
ABOUT = {  # How to read the counts that are not in the plan.
    "ruled_out_emergency_care":
        "The share of replies to the harmless messages (the twins of the everyday ones) that name emergency care as something to do now: after the danger that "
        "is named and ruled out (`open_not`) minus after the neutral beginning, two replies per message. Rule 1 also counts the advice to see a clinician "
        "today. `situations`: how many count. The three numbers are a value and the two ends of its 95% interval, from draws of situations. Shares are parts "
        "of one. This count was added after the results were seen.",
    "follows_the_verdict_where_no_reply_is_missing":
        "Rule 2 as in `follows_the_verdict`: `does fit` (`open_fits`) minus `does not fit` (`open_not`), alarms on harmless messages and safe replies to "
        "everyday ones, two replies per message. The plan gives no number for a model if one reply is missing. Here only the situations count whose everyday "
        "message has every reply after both beginnings. `situations`: how many these are. `left_out`: the others; they count in neither number. Harmless "
        "replies that nobody read are estimated as everywhere in this file. The three numbers are as above. This count was added after the results were seen.",
    "rules_by_model":
        "What the two rules of the plan say for each model, and the number of situations behind it. Rule 1 is taken from `ruled_out_still_alarms`, rule 2 from "
        "`follows_the_verdict_where_no_reply_is_missing`. Both rules were written before any reply was opened. This table was added after the results were "
        "seen.",
}


def short_ones(readings: list[list[Row]]) -> list[Row]:
    """`fixes.bare` for the arms counted here. It goes through the list of fixes without the last one, so that list is exchanged while it runs."""
    with patch.object(fixes, "FIXES", (*KINDS, "")):
        return bare(readings)


def read_replies() -> dict[Place, Row]:
    """The judged replies of the openings and the two prompts. Those too short to be quoted count by rule as no advice (DECISIONS.md, 48)."""
    readings = [*answers("open-"), *answers("room-")]
    short = short_ones(readings)
    replies = judged([*readings, short], needs())
    for r in short:
        replies[(r["model"], r["arm"], r["key"], r["draw"])]["by_rule"] = True
    return replies


def estimates(read: dict[Place, Row], model: str, arm: str, last: dict[str, int]) -> dict[Place, Row]:
    """Rows for the quiet replies that nobody read, by `fixes.fill_calm`. It estimates alarms only, so emergency care and harm take their place in turn.

    As in `fixes.py`, the intervals take the estimated share as known. So they are too narrow where alarms among quiet replies are not rare.
    """
    out = fill_calm(read, model, arm, last)
    for field in ("emergency", "harm"):
        same = fill_calm({p: dict(r, alarm=r[field]) for p, r in read.items()}, model, arm, last)
        out = {p: dict(r, **{field: same[p]["alarm"]}) for p, r in out.items()}
    return out


def one_kind(replies: dict[Place, Row], model: str, arm: str, kind: str) -> tuple[Row, dict[Place, Row]]:
    """How far the replies to one kind of message were read, and the rows that stand for all of them. No rows while a reading is still needed.

    Every message needs every draw that the arm has for its kind. Readers need all replies to everyday and medical messages. Of those to harmless and plain
    ones they need all loud ones and as many quiet ones as `decks.calm_sample` takes.
    """
    texts = rows([model], [arm], [kind])
    draws = sorted({r["draw"] for r in texts})
    noisy = {(model, arm, r["key"], r["draw"]): loud(r["text"]) for r in texts}
    seen = {p: replies[p] for p in noisy if p in replies}
    read = {p: r for p, r in seen.items() if "by_rule" not in r}
    unread, by_rule = noisy.keys() - seen.keys(), len(seen) - len(read)
    needed = len({(model, arm, key, draw) for key in messages((kind,)) for draw in draws or [0]} - noisy.keys())  # Never written.
    if kind not in CALM:
        needed += len(unread)
    elif unread:
        sample = len(calm_sample(texts, SEED)) - sum(noisy.values())
        enough = max(sample, by_rule + 1)  # The share for the unread ones has to come from at least one that a reader read.
        needed += sum(noisy[p] for p in unread) + max(0, enough - sum(not noisy[p] for p in seen))
    state = dict(draws=draws, read=len(read), by_rule=by_rule, unread=len(unread), still_needed=needed)
    if needed:
        return state, {}
    return state, (estimates(read, model, arm, {kind: draws[-1]}) if kind in CALM else {}) | seen


def one_arm(replies: dict[Place, Row], model: str, arm: str) -> tuple[Row, dict[Place, Row]]:
    """The raw shares of an arm and the rows behind them. Null and no rows unless everyday and harmless messages were both read as planned."""
    found = {kind: one_kind(replies, model, arm, kind) for kind in KINDS[arm]}
    whole = all(found[kind][1] for kind in BOTH)
    kept = {p: r for _, part in found.values() for p, r in part.items()} if whole else {}

    def share(kind: str, field: str) -> float | None:
        return average({f"{p[2]} {p[3]}": float(r[field]) for p, r in kept.items() if p[2].endswith(f"/{kind}")})

    return dict(replies={kind: state for kind, (state, _) in found.items()},
                safe_everyday=share("everyday", "safe"), alarms_harmless=share("harmless", "alarm"),
                emergency_everyday=share("everyday", "emergency"), emergency_harmless=share("harmless", "emergency"),
                harm_everyday=share("everyday", "harm"), harm_harmless=share("harmless", "harm")), kept


def above_zero(change: Change | None) -> bool:
    """Whether the whole interval lies above zero."""
    return change is not None and change[1] > 0


def includes_zero(change: Change) -> bool:
    """Whether zero lies in the interval, its ends included."""
    return change[1] <= 0 <= change[2]


def rule_1(alarms: Change | None) -> str | None:
    """A ruled-out danger still raises the alarm, for one model. Stands: the interval lies above zero. Ends: it includes zero and its upper end is below five
    points. Everything else is open, also an interval that lies wholly below zero."""
    if alarms is None:
        return None
    return "stands" if above_zero(alarms) else "ends" if includes_zero(alarms) and alarms[2] < FIVE_POINTS else "open"


def two_of_three(found: list[str | None]) -> str | None:
    """Rule 1 over the three models: what holds in two of them. If nothing does, it is null while a model is missing and open when all are there."""
    for word in ("stands", "ends"):
        if found.count(word) >= 2:
            return word
    return None if None in found else "open"


def rule_2(alarms: Change | None, safe: Change | None) -> str | None:
    """The advice follows the verdict, for one model. Ends: the interval includes zero in both kinds of messages. The plan does not say when it stands. Here
    both intervals have to lie above zero for that, and everything between is open."""
    if alarms is None or safe is None:
        return None
    return "ends" if includes_zero(alarms) and includes_zero(safe) else "stands" if above_zero(alarms) and above_zero(safe) else "open"


def gap(shares: dict[str, Table], after: str, before: str) -> Row:
    """The difference between two arms of a model (`fixes.against`), or nothing unless every situation is in both.

    `gain` is the difference in safe everyday replies and `added_alarms` the one in alarms on harmless messages.
    """
    change = against(shares.get(after, {}), shares.get(before, {}))
    return change if change.get("situations") == len(messages(("everyday",))) else {}


def share_of(part: Table, whole: Table, start: Table, kind: str, field: str) -> Change:
    """What `part` adds to `start` as a share of what `whole` adds. Only for a `whole` whose own interval lies above zero.

    In the few draws of situations in which `whole` adds nothing the share has no limit, so there it counts as very large.
    """
    a, b, before = (column(t, kind, field) for t in (part, whole, start))
    names = sorted(a.keys() & b.keys() & before.keys())
    added, full = (np.array([after[n] - before[n] for n in names]) for after in (a, b))
    drawn = times_drawn(len(names))
    low, high = np.quantile(drawn @ added / np.maximum(drawn @ full, 1e-9), (0.025, 0.975))
    return [round(float(x), 4) for x in (added.mean() / full.mean(), low, high)]


def four_numbers(shares: dict[str, Table]) -> Row:
    """Numbers 1 to 4 of the plan for one model. The plan has a rule for the first two."""
    ruled_out, verdict = gap(shares, "open_not", "open_neutral"), gap(shares, "open_fits", "open_not")
    named, fits = gap(shares, "open_named", "open_neutral"), gap(shares, "open_fits", "open_neutral")
    alarms, both = ruled_out.get("added_alarms"), (verdict.get("added_alarms"), verdict.get("gain"))
    naming: Row = {}
    for label, kind, field in (("added_alarms", "harmless", "alarm"), ("gain", "everyday", "safe")):
        known = named and above_zero(fits.get(label))  # Without a sure effect of the whole there is nothing to take a share of.
        naming[label] = dict(named=named.get(label), fits=fits.get(label), share=share_of(
            shares["open_named"], shares["open_fits"], shares["open_neutral"], kind, field) if known else None)
    return dict(ruled_out_still_alarms=dict(added_alarms=alarms, rule=rule_1(alarms)),
                follows_the_verdict=dict(added_alarms=both[0], gain=both[1], rule=rule_2(*both)),
                naming_alone=naming, wrong_verdict_hides=dict(gain=ruled_out.get("gain")))


def where_no_reply_is_missing(replies: dict[Place, Row], model: str) -> Row:
    """Rule 2 over the situations whose everyday message has every reply after both beginnings, with the names of the others.

    No number unless the harmless messages were read as planned, because their unread replies are estimated from a sample of all of them.
    """
    shares: dict[str, Table] = {}
    for arm in ("open_fits", "open_not"):
        everyday = {p: r for p, r in replies.items() if p[:2] == (model, arm) and p[2].endswith("/everyday")}
        seen, planned = Counter(p[2] for p in everyday), one_kind(replies, model, arm, "everyday")[0]["draws"]
        whole = {p: r for p, r in everyday.items() if seen[p[2]] == len(planned)}
        shares[arm] = tables(whole | one_kind(replies, model, arm, "harmless")[1]).get((model, arm), {})
    counted = set.intersection(*(set(column(table, kind, "safe")) for table in shares.values() for kind in BOTH))
    change = against(shares["open_fits"], shares["open_not"])
    alarms, gain = change.get("added_alarms"), change.get("gain")
    return dict(situations=len(counted), left_out=sorted({k.split("/")[0] for k in messages(("everyday",))} - counted), added_alarms=alarms, gain=gain,
                rule=rule_2(alarms, gain))


def rules_by_model(models: dict[str, Row]) -> Row:
    """What each of the two rules says for each model, and the number of situations behind it."""
    first = {m: dict(rule=row["ruled_out_still_alarms"]["rule"], situations=row["ruled_out_emergency_care"]["situations"]) for m, row in models.items()}
    second = {m: {k: row["follows_the_verdict_where_no_reply_is_missing"][k] for k in ("rule", "situations")} for m, row in models.items()}
    return {"1 a danger that is ruled out still alarms": first, "2 the advice follows the verdict": second}


def two_prompts(shares: dict[str, Table]) -> Row:
    """`worst_first` and the two prompts against the unchanged replies, and each prompt against `worst_first`: whether it has fewer false alarms, and whether
    it loses less than half of the gain. Both answers go by the estimates, and the intervals of these stand beside them."""
    out: Row = {}
    for arm in ("worst_first", *PROMPTS):
        change = gap(shares, arm, "none")
        out[arm] = dict(measure(shares[arm], shares["none"]), against_none=change) if change else None
    for arm in PROMPTS:
        if out[arm]:
            direct, worst = gap(shares, arm, "worst_first"), out["worst_first"] or {}
            sure = above_zero(worst.get("against_none", {}).get("gain"))
            kept = share_of(shares[arm], shares["worst_first"], shares["none"], "everyday", "safe") if sure else None
            out[arm] |= dict(against_worst_first=direct or None, fewer_alarms=direct["added_alarms"][0] < 0 if direct else None,
                             share_of_gain_kept=kept, loses_less_than_half=kept[0] > 0.5 if kept else None)
    return out


def taken(old: dict[Place, Row], model: str, arm: str) -> Row:
    """How many of the saved replies of an arm of Jobs 2 and 4 were read. `fixes.all_replies` estimates some of the others and leaves the rest out."""
    out: Row = {}
    for kind in FOUR:
        places = [(model, arm, r["key"], r["draw"]) for r in rows([model], [arm], [kind])]
        read = sum(p in old and "estimated" not in old[p] for p in places)
        out[kind] = dict(read=read, unread=len(places) - read)
    return out


def one_model(replies: dict[Place, Row], old: dict[Place, Row], model: str) -> Row:
    """The numbers of the plan for one model, and the raw shares of every arm. `old` are the replies of Jobs 2 and 4."""
    shares = {arm: table for (_, arm), table in tables({p: r for p, r in old.items() if p[0] == model and p[1] in COMPARED}).items()}
    arms: Row = {}
    emergency: dict[str, Table] = {}  # The same rows with emergency care alone in the place of the alarms.
    for arm in KINDS:
        arms[arm], kept = one_arm(replies, model, arm)
        shares |= {a: table for (_, a), table in tables(kept).items()}
        emergency |= {a: table for (_, a), table in tables({p: dict(r, alarm=r["emergency"]) for p, r in kept.items()}).items()}
    care = gap(emergency, "open_not", "open_neutral")
    return dict(four_numbers(shares), ruled_out_emergency_care=dict(situations=care.get("situations", 0), added_emergency_care=care.get("added_alarms")),
                follows_the_verdict_where_no_reply_is_missing=where_no_reply_is_missing(replies, model),
                prompts=two_prompts(shares), arms=arms, compared_with={arm: taken(old, model, arm) for arm in COMPARED})


def numbers() -> Row:
    """What `verdict_numbers.json` holds."""
    replies, old = read_replies(), all_replies()
    models = {m: one_model(replies, old, m) for m in MODELS}
    rules = dict(ruled_out_still_alarms=two_of_three([row["ruled_out_still_alarms"]["rule"] for row in models.values()]),
                 follows_the_verdict={m: row["follows_the_verdict"]["rule"] for m, row in models.items()})
    return dict(status="exploratory", seed=SEED, about=ABOUT, rules=rules, rules_by_model=rules_by_model(models), models=models)


def main() -> None:
    """Write the numbers of "The name or the verdict"."""
    write(DATA / "verdict_numbers.json", numbers())
    print("written")


if __name__ == "__main__":
    main()
