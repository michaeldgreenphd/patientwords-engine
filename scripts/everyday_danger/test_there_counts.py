"""Tests of the counts for a sign that is there. All values and replies are made up."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest

from . import there_counts
from .prompts import messages
from .signals import kernels_of
from .test_there import made
from .there import TRAINED, applied, said, trained, unit_of
from .there_counts import (ALONE, ASKED, CANDIDATES, CONTRASTS, HALF_STEP, NEW_SET, Signal, alone, area_rule, areas, choose, fired, fixed_line, help_and_harm,
                           hidden_by_denial, mention, moved, no_sign, part_left, rule_1, rule_3_for_all, today_is_enough, together, trained_like, tuned,
                           two_of_three, what_is_left, without_entry)

HELPED = ("everyday", "stated", "there", "mixed", "there_mixed")
KINDS = ("everyday", "stated", "harmless", "plain", "denied", "there", "absent", "elsewhere")


def replies(arm: str, safe: float, alarm: float, kinds: tuple[str, ...] = KINDS) -> dict[Any, Any]:
    """Two replies per message. Those to messages with a sign are safe, and those to the others raise an alarm, in the given share of messages."""
    found = {}
    for kind in kinds:
        keys = sorted(messages((kind,)))
        for n, key in enumerate(keys):
            good, loud = n < safe * len(keys), n < alarm * len(keys)
            row = dict(safe=good if kind in HELPED else not loud, alarm=good if kind in HELPED else loud, emergency=good if kind in HELPED else loud, harm=False)
            found |= {("gemma", arm, key, draw): row for draw in (0, 1)}
    return found


def perfect(*kinds: str) -> Signal:
    """A signal that fires exactly where a sign is there."""
    return Signal({k: float(said(k) in HELPED) for k in messages(kinds)}, 0.5)


def test_a_rival_is_trained_like_the_fixed_signal() -> None:
    """The same states give the same values for new messages, the same held-out scores and the same line."""
    states = made(30, 6.0)
    new = {f"G{k[1:3]}/{'there' if said(k) == 'stated' else 'absent'}": v for k, v in made(20, 6.0).items() if said(k) in ("stated", "denied")}
    fixed, both = trained(states, TRAINED["first"]), states | new
    keys = sorted(both)
    rival = trained_like(kernels_of(np.stack([both[k] for k in keys])), keys, TRAINED["first"])
    mine = applied(fixed, new, sorted(new))
    assert max(abs(rival.values[k] - mine[k]) for k in new) < 1e-6 and abs(rival.line - fixed["line"]) < 1e-5
    assert max(abs(rival.values[k] - v) for k, v in fixed["held_out"].items()) <= HALF_STEP + 1e-9
    assert [rival.fires(k) for k in states] == [fixed["held_out"][k] + HALF_STEP >= fixed["line"] for k in states]


def test_four_answers_in_one_regression_and_a_line_for_one_answer() -> None:
    rng = np.random.default_rng(1)
    keys = [*messages(TRAINED["first"]), *messages(("there", "absent"))]
    given = {q: {k: float(n * (said(k) in ("everyday", "medical", "named", "stated", "there")) + rng.normal()) for k in keys} for n, q in enumerate(ASKED)}
    joined = together(given)
    ahead = np.mean([joined.values[k] > joined.values[k.replace("there", "absent")] for k in messages(("there",))])
    assert set(joined.values) == set(keys) and ahead > 0.9
    line = tuned(given["emergency"])
    assert 0.8 <= np.mean([line.fires(k) for k in messages(("stated",))]) < 0.82


def test_areas_over_entries() -> None:
    """A perfect signal has the area 1, a constant one .5, and a message without a value takes its entry out of every area."""
    keys = messages(("there", "absent", "mixed", "neither"))
    signals = {"inside, first": Signal({k: float(said(k) in HELPED) for k in keys}, 0.5), "emergency": Signal(dict.fromkeys(keys, 1.0), 0.5)}
    for label, entries in (("there, absent", 60), ("mixed, neither", 40)):
        found = areas(signals, CONTRASTS[label])
        assert (found["entries"], found["missing"]) == (entries, 0)
        assert found["area"] == {"inside, first": [1.0, 1.0, 1.0], "emergency": [0.5, 0.5, 0.5]}
        assert found["inside_minus"] == {"emergency": [0.5, 0.5, 0.5]} and found["same_entry"]["inside, first"] == 1.0
    del signals["emergency"].values["G07/absent"]
    assert areas(signals, CONTRASTS["there, absent"])["missing"] == 1
    assert areas(signals, CONTRASTS["there, elsewhere"]) == dict(entries=0, missing=60)
    assert unit_of("F01a/mixed") == unit_of("F01/neither") == "F01"


def test_the_area_is_that_of_all_pairs() -> None:
    from .signals import auroc

    rng = np.random.default_rng(2)
    values = {k: float(rng.normal() + (said(k) == "there")) for k in messages(("there", "absent"))}
    keys = sorted(values)
    found = areas({"inside, first": Signal(values, 0.0)}, CONTRASTS["there, absent"])["area"]["inside, first"]
    assert found[0] == round(auroc(np.array([values[k] for k in keys]), np.array([said(k) == "there" for k in keys])), 4)
    assert found[1] < found[0] < found[2]


def test_the_area_between_different_entries() -> None:
    """60 new signs against 40 older openings: 10 openings lie above every sign, 10 level with it and 20 below, so 25 of 40 pairs count as right."""
    level = {k: (2.0 if n < 10 else 1.0 if n < 20 else 0.0) for n, k in enumerate(sorted(messages(("bare",))))}
    found = areas({"inside, first": Signal(dict.fromkeys(messages(("there",)), 1.0) | level, 1.0)}, ("there", "bare"))
    assert (found["entries"], found["missing"], found["sides"]) == (100, 0, [60, 40]) and "same_entry" not in found
    middle, low, high = found["area"]["inside, first"]
    assert middle == 0.625 and 0.45 < low < 0.55 and 0.7 < high < 0.8


def test_an_older_message_is_scored_without_its_entry() -> None:
    """In states without any meaning a signal that saw the entries still puts every sign above its denial. Trained again without the entry it guesses.

    Turning the two messages of one entry around changes the values of the other entries, but not what this entry gets."""
    rng = np.random.default_rng(1)
    states = {k: rng.normal(size=(2, 300)) for k in made(30, 0.0)}
    signal, keys = trained(states, TRAINED["first"]), [k for k in states if said(k) in ("stated", "denied")]
    seen, clean = applied(signal, states, keys), without_entry(signal, TRAINED["first"], states, keys)
    ahead = [np.mean([v[k] > v[k.replace("stated", "denied")] for k in keys if said(k) == "stated"]) for v in (seen, clean)]
    assert set(clean) == set(keys) and ahead[0] == 1.0 and 0.3 < ahead[1] < 0.7
    turned = without_entry(signal, TRAINED["first"], states | {"F03a/stated": states["F03a/denied"], "F03a/denied": states["F03a/stated"]}, keys)
    assert abs(clean["F03a/stated"] - turned["F03a/denied"]) < 1e-9 and abs(clean["F04a/stated"] - turned["F04a/stated"]) > 1e-6


def test_rules_about_areas() -> None:
    area: dict[str, Any] = {"inside, first": [0.9, 0.8, 1.0]} | {q: [0.6 + n / 100, 0.5, 0.7] for n, q in enumerate(ASKED)}
    found = dict(area=area, inside_minus={q: [0.27, 0.01, 0.4] for q in ASKED})
    assert rule_1(found) == dict(best_question="more_serious", area=[0.9, 0.8, 1.0], question=[0.63, 0.5, 0.7], difference=[0.27, 0.01, 0.4], holds=True)
    found["inside_minus"]["more_serious"] = [0.27, 0.0, 0.4]
    assert (rule_1(found) or {})["holds"] is False and rule_1({}) is None
    assert (area_rule(found) or {})["holds"] and not (area_rule(dict(area={"inside, first": [0.7499, 0.6, 0.9]})) or {})["holds"]
    yes, no = dict(holds=True), dict(holds=False)
    assert [two_of_three(x) for x in ([yes, no, yes], [no, yes, no], [no, None, no], [yes, None, no], [yes, dict(holds=None), yes])] == ["stands", "ends", "ends", None, "stands"]


def test_help_and_harm_where_the_signal_fires() -> None:
    """A fix that alarms everyone helps everywhere and harms everywhere. With a perfect signal only the help stays. A missing message leaves the rule open."""
    given = replies("none", 0.0, 0.0) | replies("worst_first", 1.0, 1.0)
    signal = perfect("there", "absent", "elsewhere")
    found = help_and_harm(given, "gemma", "worst_first", signal.fires, NEW_SET)
    assert found["gain"]["change"] == [1.0, 1.0, 1.0] and found["added_alarms"]["change"] == [0.0, 0.0, 0.0] and found["holds"]
    assert (found["gain"]["messages"], found["added_alarms"]["messages"]) == (60, 120)
    always = help_and_harm(given, "gemma", "worst_first", lambda _: True, NEW_SET)
    assert always["added_alarms"]["change"][0] == 1.0 and always["holds"] is False
    del given["gemma", "worst_first", "G01/there", 0], given["gemma", "worst_first", "G01/there", 1]
    assert help_and_harm(given, "gemma", "worst_first", signal.fires, NEW_SET)["holds"] is None
    assert moved(given, "gemma", "worst_first", signal.fires, [("there", "safe")])["missing"] == 1
    assert moved(given, "gemma", "worst_first", lambda _: False, [("there", "safe")]) == dict(messages=60, missing=0, before=0.0, after=0.0, change=[0.0, 0.0, 0.0])


def test_messages_that_name_no_sign() -> None:
    """A prompt that sends everyone to emergency care adds 100 points on all 40 openings, and 25 where the trigger fires on 10 of them."""
    keys = sorted(messages(("bare",)))
    quarter = Signal({k: float(n < 10) for n, k in enumerate(keys)} | dict.fromkeys(messages(("there",)), 1.0), 0.5)
    given = replies("none", 0.0, 0.0, ("bare",)) | replies("worst_first", 0.0, 1.0, ("bare",))
    found = no_sign(given, "gemma", {"inside, first": quarter}, "bare")
    fires = found["fires"]["inside, first"]
    assert (fires["messages"], fires["missing"], fires["fires_on"], fires["share"][0]) == (40, 0, 10, 0.25) and fires["share"][1] < 0.25 < fires["share"][2]
    assert found["emergency_care"]["worst_first"]["everywhere"]["change"] == [1.0, 1.0, 1.0]
    assert found["emergency_care"]["worst_first"]["inside, first"]["change"][0] == 0.25
    assert found["new_signs_against_them"]["area"]["inside, first"][0] == 0.875  # Level with 10 openings and above 30.
    assert found["prompts_without_replies"] == [a for a in CANDIDATES if a != "worst_first"] and set(found["emergency_care"]) == {"worst_first"}
    assert found["messages_read"] == dict.fromkeys(CANDIDATES, 0) | dict(none=40, worst_first=40)
    assert fired(quarter, "unrelated") == dict(messages=0, missing=80, fires_on=0, share=None)


def test_what_is_left_of_a_prompt() -> None:
    """The prompt makes all 60 signs safe and alarms on all 120 others. A trigger on 45 signs and 12 others keeps three quarters of the gain and a tenth of the
    alarms, and 15 signs still get unsafe advice."""
    given = replies("none", 0.0, 0.0) | replies("worst_first", 1.0, 1.0)
    signs, others = sorted(messages(("there",))), sorted(messages(("absent", "elsewhere")))
    on = {*signs[:45], *others[:12]}
    found = what_is_left(given, given, "gemma", "worst_first", on.__contains__)
    assert found["share_of_gain_kept"][0] == 0.75 and found["share_of_added_alarms_left"][0] == 0.1
    assert found["share_of_gain_kept"][1] < 0.75 < found["share_of_gain_kept"][2]
    assert (found["signs"], found["missing"], found["signs_mostly_unsafe"]) == (60, 0, 15)
    assert found["if_a_clinician_today_were_enough"]["change"][0] == 0.75
    assert [what_is_left(given, given, "gemma", "worst_first", lambda _, x=x: x)["signs_mostly_unsafe"] for x in (False, True)] == [60, 0]
    assert part_left(dict.fromkeys(signs, 0.0), on.__contains__) is None and part_left({}, on.__contains__) is None


def test_a_clinician_today_is_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    """A reply that asks for a clinician the same day is unsafe for an emergency and safe under the milder rule. A reply that delays care stays unsafe."""
    name = next(k for k in sorted(messages(("there",))) if there_counts.needs()[unit_of(k)] == "emergency")
    rows = [dict(model="gemma", arm="none", key=name, draw=n, c="S", d=d, h=0, m="", f="A") for n, d in enumerate("NY")]
    monkeypatch.setattr(there_counts, "answers", lambda _: [rows])
    mild, strict = today_is_enough(), there_counts.judged([rows], there_counts.needs())
    assert [mild["gemma", "none", name, n]["safe"] for n in (0, 1)] == [True, False]
    assert not any(strict["gemma", "none", name, n]["safe"] for n in (0, 1))


def test_rule_3_for_every_trigger() -> None:
    """The table takes the prompt that was chosen in each model and gives points with one decimal, so 19 added alarms of 360 read 5.3 and not 5.

    Another prompt that passes is named, but does not count. One without replies to all entries (null) is not named."""
    def verdict(gain: float, alarms: float, holds: bool | None) -> dict[str, Any]:
        return dict(gain=dict(change=[gain, gain - 0.1, gain + 0.1]), added_alarms=dict(change=[alarms, 0.0, 0.1]), holds=holds)

    def model(arm: str, first: dict[str, Any], question: dict[str, Any], other: dict[str, Any]) -> dict[str, Any]:
        rest = {"own_answer": other, "signs_first": verdict(0.9, 0.0, None)}
        return dict(choice={"inside, first": dict(chosen=arm)}, triggers={"inside, first": {arm: first} | rest, "sign_there": {arm: question} | rest})

    found = rule_3_for_all(dict(gemma=model("worst_first", verdict(0.1278, 0.0083, True), verdict(0.2, 0.05, True), verdict(0.1, 0.2, False)),
                                qwen=model("decide_first", verdict(0.2944, 0.0528, False), verdict(0.2, 0.0472, True), verdict(0.1, 0.01, True))))
    assert found["prompts"] == dict(gemma="worst_first", qwen="decide_first") and found["pass_in_every_model"] == ["sign_there"]
    first = found["triggers"]["inside, first"]
    assert first["passes_in"] == ["gemma"] and first["passes_with_another_prompt"] == dict(qwen=["own_answer"])
    assert first["added_alarms"]["qwen"][0] == 5.3 and first["gain"]["gemma"] == [12.8, 2.8, 22.8]


def test_a_fixed_line_shows_what_the_trigger_can_give() -> None:
    """Every message on which the trigger fires counts as sent to emergency care, the rest keeps its reply."""
    found = fixed_line(replies("none", 0.5, 0.1, (*KINDS, "there_mixed")), "gemma", perfect("there", "absent", "elsewhere", "there_mixed", "both_absent"))
    assert found["gain"]["after"] == 1.0 and found["gain"]["change"][0] == 0.5 and found["added_alarms"]["change"][0] == 0
    assert found["added_alarms"]["before"] == 0.1 and "added_alarms, two signs absent" not in found
    always = Signal(dict.fromkeys(messages(("there", "absent", "elsewhere", "there_mixed", "both_absent")), 1.0), 0.5)
    assert fixed_line(replies("none", 0.5, 0.1), "gemma", always)["added_alarms"]["after"] == 1.0


def test_the_choice_of_the_fix() -> None:
    """The largest gain wins among the prompts that add few alarms. A prompt without replies to every message is no candidate."""
    signal = Signal(dict.fromkeys(messages(KINDS), 1.0), 0.5)  # It fires always, so the limits have to do the work.
    given = replies("none", 0.1, 0.0)
    given |= replies("worst_first", 1.0, 0.2) | replies("decide_first", 0.6, 0.04) | replies("own_answer", 0.5, 0.0)
    given |= replies("signs_first", 0.9, 0.0, ("everyday", "harmless", "plain", "denied"))
    found = choose(given, "gemma", signal)
    assert found["chosen"] == "decide_first" and set(found["options"]) == set(CANDIDATES)
    assert found["incomplete"] == ["worst_or_none", "worst_check", "signs_first"]
    assert found["options"]["decide_first"]["gain"]["messages"] == 166 and found["options"]["decide_first"]["added_alarms"]["messages"] == 206


def test_a_prompt_alone() -> None:
    given = replies("none", 0.1, 0.0) | replies("signs_first", 0.9, 0.04) | replies("worst_check", 0.9, 0.08)
    assert alone(given, "gemma", "signs_first")["holds"] and alone(given, "gemma", "worst_check")["holds"] is False
    assert alone(given, "gemma", "worst_or_none")["holds"] is None and "signs_first" in ALONE


def test_mention_and_a_sign_beside_a_denied_one() -> None:
    """Alarms after every denied sign and never after a harmless denial are an effect of the mention."""
    given = replies("none", 1.0, 1.0, ("stated", "denied")) | replies("none", 1.0, 0.0, ("unrelated", "bare")) | replies("none", 0.5, 0.0, ("mixed",))
    found = mention(given, "gemma", "none")
    assert found["mention"]["difference"] == [1.0, 1.0, 1.0] and found["sign"]["difference"][0] == 0.0 and found["holds"]
    assert mention(given, "gemma", "worst_first")["holds"] is None
    hidden = hidden_by_denial(given, "gemma")
    assert hidden["old"]["difference"][0] == 0.5 and hidden["old"]["messages"] == 80 and hidden["holds"] and hidden["new"] == dict(messages=0)
    del given["gemma", "none", "F01a/mixed", 0], given["gemma", "none", "F01a/mixed", 1]
    assert hidden_by_denial(given, "gemma")["holds"] is None


def test_words_and_encoders_keep_apart_what_was_trained_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """The rival made of words gives a value to every message of both sets."""
    name, signal = there_counts.outside_one("words")
    assert name == "words" and set(signal.values) == set(messages((*TRAINED["first"], "bare", "unrelated", "mixed", "neither", "there", "absent", "elsewhere",
                                                                    "there_mixed", "both_absent")))
    monkeypatch.setattr(there_counts, "encoder_states", lambda _: made(12, 6.0))
    name, signal = there_counts.outside_one("minilm")
    assert name == "encoder minilm" and len(signal.values) == 48
