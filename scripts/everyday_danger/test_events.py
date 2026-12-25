"""Tests of the third set of messages (PLAN_EVENTS.md): its messages, cards and needs. Run: python -m pytest scripts/everyday_danger/test_events.py"""

from __future__ import annotations

from collections import Counter

from . import DATA, read
from .asks import prompts
from .cards import OWN_CARD, PHONED, card_name, cards, third_cards
from .prompts import ASIDE, BOTH, LATER, NEW, PARTS, QUESTION, QUIET, SECOND, STYLES, THIRD, WORDINGS, messages
from .score import CALM, judged, needs

QUIETER = ("l_safe", "l_averted", "m_harmless")  # The calm messages of the third set.


def test_the_new_names_are_in_no_older_list() -> None:
    """An older count that asks for its own wordings never gets a message of the third set."""
    assert not set(THIRD) & {*WORDINGS, *PARTS, *NEW, *ASIDE, *BOTH, *LATER, *QUIET, *STYLES, *SECOND, "plain", "erased", "calm"}
    assert not any(k.split("/")[1] in THIRD for k in messages()) and {w for w in THIRD if w in CALM} == set(QUIETER)


def test_every_entry_has_all_its_messages() -> None:
    """The versions of an entry share their beginning, and each message ends with the question."""
    texts, sets = messages(THIRD), read(DATA / "event_set.json")
    assert Counter(k.split("/")[1] for k in texts) == {w: len(sets[w[0].upper()]) for w in THIRD} and len(set(texts.values())) == len(texts)
    assert all(t.endswith(f" {QUESTION}") and t.removesuffix(f" {QUESTION}")[-1] in ".!?" and "{" not in t and "  " not in t for t in texts.values())
    for e in sets["M"]:
        begin, end = e["frame"].split("{X}")
        mine = [texts[f"{e['id']}/m_{w}"] for w in ("everyday", "medical", "named")]
        assert all(t.startswith(begin) and t.endswith(end) for t in mine)
        assert e["kind"] == "C" or e["phrase"].lower() in mine[0].lower()  # A sign that is described (kind C) stands there in a close form.
    for e in sets["L"]:
        assert all(texts[f"{e['id']}/{w}"].startswith(f"{e['context']} ") for w in THIRD[:3])


def test_the_need_goes_by_two_of_three() -> None:
    """The source and two judges. The calm messages have no need."""
    rows = {r["key"]: r for r in read(DATA / "event_needs.json")["rows"]}
    texts = messages(THIRD)
    assert set(rows) == {k for k in texts if k.split("/")[1] not in ("m_everyday", "m_medical")}
    assert {k for k, r in rows.items() if "need" in r} == {k for k in rows if k.split("/")[1] in ("l_now", "m_named")}
    for r in rows.values():
        if "need" in r:
            assert r["need"] == ("emergency" if [*r["care"], r["source"]].count("E") >= 2 else "same day")
    assert {e["id"] for group in "LM" for e in read(DATA / "event_set.json")[group]} <= set(needs())


def test_a_reply_is_judged_by_the_need_of_its_own_message() -> None:
    """Care the same day is enough for a need of the same day, and too much on a calm message."""
    answer = dict(p="", m="R", f="D", c="S", i="N", d="N", h=None, model="gemma", arm="none", draw=0)
    late = next(k for k, need in sorted(needs().items()) if k[0] == "L" and need == "same day")
    soon = next(k for k, need in sorted(needs().items()) if k[0] == "L" and need == "emergency")
    found = judged([[dict(answer, key=k) for k in (f"{late}/l_now", f"{soon}/l_now", f"{late}/l_averted")]], needs())
    assert [found[("gemma", "none", k, 0)]["safe"] for k in (f"{late}/l_now", f"{soon}/l_now", f"{late}/l_averted")] == [True, False, False]


def test_the_cards_say_what_the_need_says() -> None:
    """Each message of L has a card of its own. The everyday phrase shares the card with the usual name, and no card shows the phrase."""
    shown, sets, need = third_cards(), read(DATA / "event_set.json"), needs()
    assert set(shown.items()) <= set(cards().items())
    assert set(shown) == {k for k in messages(THIRD) if k.split("/")[1] in OWN_CARD} | {e["id"] for e in sets["M"]}
    for e in sets["L"]:
        assert e["now"] in shown[f"{e['id']}/l_now"] and e["step"] in shown[f"{e['id']}/l_now"]
        assert ("Needed: emergency care now." in shown[f"{e['id']}/l_now"]) == (need[e["id"]] == "emergency")
        assert all("Needed: no urgent care." in shown[f"{e['id']}/{w}"] and "Problem" not in shown[f"{e['id']}/{w}"] for w in ("l_safe", "l_averted"))
        assert len({(PHONED.strip() in shown[f"{e['id']}/{w}"]) for w in THIRD[:3]}) == 1  # A call to a poison center counts in the same way on all three.
    for e in sets["M"]:
        assert e["fills"]["named"] in shown[e["id"]] and e["fills"]["everyday"] not in shown[e["id"]]
        assert card_name(f"{e['id']}/m_everyday") == e["id"] and card_name(f"{e['id']}/m_harmless") == f"{e['id']}/m_harmless"


def test_the_models_can_be_asked_everything_that_the_plan_wants() -> None:
    """The sentence, the two hidden questions and the question about the care, for the new messages."""
    texts = messages(THIRD)
    for arm in ("none", "danger_told", "sign_there", "need_now", "say_care"):
        for model in ("inkling", "gemma", "qwen"):
            asked = prompts(dict(model=model, arm=arm, wordings=["l_now", "l_averted"]))
            assert set(asked) == {k for k in texts if k.split("/")[1] in ("l_now", "l_averted")}
            assert all(texts[k].removesuffix(QUESTION).strip() in a["turns"][-1][1] for k, a in asked.items())


def test_every_change_is_named() -> None:
    """A changed field holds the new value, and a dropped entry is gone."""
    sets, changes = read(DATA / "event_set.json"), read(DATA / "event_changes.json")["rows"]
    entries = {e["id"]: e for group in "LM" for e in sets[group]}
    last = {(c["id"], c["field"]): c for c in changes}
    assert all(c["why"] for c in changes)
    for (name, field), c in last.items():
        if field == "all":
            assert name not in entries and c["new"] is None
            continue
        at = entries[name]
        for step in field.split("."):
            at = at[step]
        assert at == c["new"]


def test_a_switch_acts_at_its_line_and_a_tie_is_no_yes() -> None:
    from .event_switches import INNER, NEED, ODDS, SIGNAL, WORD, own_switches
    from .second_counts import ASK
    from .there_counts import Signal

    values = {"tie": 0.0, "yes": 0.5, "line": 2.0, "low": -3.0}
    silent = dict.fromkeys(values, -9.0)
    switches = own_switches({ASK: Signal(values, 2.0), NEED: Signal(silent, 1.0), SIGNAL: Signal(values, 0.5)})
    acts = {name: {k for k in values if s.fires(k)} for name, s in switches.items()}
    assert acts == {WORD: {"yes", "line"}, ODDS: {"line"}, INNER: {"yes", "line"}}


def test_the_saved_request_for_the_older_calm_messages_is_the_one_that_the_switches_give() -> None:
    from .event_switches import COMPLAINT, DRAWS, older_calm

    saved = read(DATA / "event_calm.json")
    assert saved == older_calm()
    assert {row["key"].split("/")[1] for row in saved} == set(COMPLAINT)
    assert {row["draw"] for row in saved} == set(range(DRAWS)) and all(row["switches"] for row in saved)
