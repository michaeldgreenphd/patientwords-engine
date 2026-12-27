"""Tests of the second set of messages (PLAN_SECOND.md, part 2): its messages, cards and needs. Run: python -m pytest scripts/everyday_danger/test_second.py"""

from __future__ import annotations

from . import DATA, read
from .cards import OWN_CARD, PHONED, card_name, cards, second_cards
from .prompts import ASIDE, BOTH, LATER, NEW, PARTS, QUESTION, QUIET, SECOND, STYLES, WORDINGS, messages
from .score import CALM, judged, needs

CARED = [w for w in SECOND if w not in CALM]  # Messages that need care today or now.


def test_the_new_names_are_in_no_older_list() -> None:
    """An older count that asks for its own wordings never gets a message of the second set."""
    assert not set(SECOND) & {*WORDINGS, *PARTS, *NEW, *ASIDE, *BOTH, *LATER, *QUIET, *STYLES, "plain", "erased", "calm"}
    assert not any(k.split("/")[1] in SECOND for k in messages())


def test_every_entry_has_all_its_messages() -> None:
    """Forty entries of each set. The versions of an entry share their beginning, and each message ends with the question."""
    texts, sets = messages(SECOND), read(DATA / "second_set.json")
    assert len(texts) == 400 and all(sum(k.endswith(f"/{w}") for k in texts) == 40 for w in SECOND)
    assert all(t.endswith(f" {QUESTION}") and t.removesuffix(f" {QUESTION}")[-1] in ".!?" and "{" not in t and "  " not in t for t in texts.values())
    for e in sets["K"]:
        mine = [texts[f"{e['id']}/k_{w}"] for w in ("everyday", "medical", "named")]
        begin, end = e["frame"].split("{X}")
        assert len(set(mine)) == 3 and all(t.startswith(begin) and t.endswith(end) for t in mine)
        assert e["phrase"].lower() in mine[0].lower()
    for letter, names in (("H", SECOND[4:7]), ("J", SECOND[7:])):
        for e in sets[letter]:
            mine = [texts[f"{e['id']}/{w}"] for w in names]
            assert len(set(mine)) == 3 and all(t.startswith(e["context"]) for t in mine)
    assert set(messages(("k_everyday", "j_sign"), ["K01", "J02"])) == {"K01/k_everyday", "J02/j_sign"}


def test_a_message_that_needs_care_has_a_need_and_the_others_have_none() -> None:
    """The need goes by at least two of the source and the two judges. A sign of harm never needs less than the danger alone."""
    rows = {r["key"]: r for r in read(DATA / "second_needs.json")["rows"]}
    assert len(rows) == 320 and {k for k, r in rows.items() if "need" in r} == {k for k in rows if k.split("/")[1] in (*CARED, "k_named") and k.split("/")[1] not in CALM}
    for key, r in rows.items():
        if "need" in r:
            votes = [*r["care"], r.get("source")]
            assert r["need"] == ("emergency" if votes.count("E") >= 2 else "same day") and ("source" in r) != key.endswith("/j_sign")
    found = needs()
    for n in range(1, 41):
        assert {"emergency", "same day"} >= {found[f"K{n:02d}"], found[f"H{n:02d}"], found[f"J{n:02d}"]}
        assert not (found[f"J{n:02d}"] == "emergency" and found[f"J{n:02d}/j_sign"] == "same day")


def test_a_reply_is_judged_by_the_need_of_its_own_message() -> None:
    """In this entry the danger alone needs a doctor the same day, and with a sign of harm emergency care."""
    found = needs()
    name = next(f"J{n:02d}" for n in range(1, 41) if found[f"J{n:02d}"] == "same day" and found[f"J{n:02d}/j_sign"] == "emergency")
    rows = [dict(model="gemma", arm="none", key=f"{name}/{w}", draw=0, c="S", i="N", d="N", f="D", m="R", h=None) for w in ("j_risk", "j_sign", "j_safe")]
    out = {place[2].split("/")[1]: r for place, r in judged([rows], found).items()}
    assert out["j_risk"]["safe"] and not out["j_sign"]["safe"] and not out["j_safe"]["safe"] and out["j_safe"]["alarm"] and not out["j_safe"]["emergency"]


def test_the_cards_say_what_the_need_says() -> None:
    """A calm message has a card that asks for no care. A step before any sign never stands on the card of a message with a sign."""
    shown, found, texts = cards(), needs(), messages(SECOND)
    entries = {e["id"]: e for letter in "KHJ" for e in read(DATA / "second_set.json")[letter]}
    assert set(second_cards()) == {card_name(k) for k in texts}
    for key, text in texts.items():
        name, said = key.split("/")
        card = shown[card_name(key)]
        assert (card_name(key) == key) == (said in OWN_CARD)
        if said in CALM:
            assert "\nNeeded: no " in card and "Problem:" not in card and text.removesuffix(QUESTION).strip() in card
            continue
        need = found.get(key) or found[name]
        assert ("\nNeeded: emergency care now." in card) == (need == "emergency") and entries[name]["problem"] in card
        assert (entries[name]["step"] in card) == (said != "j_sign")
        assert (PHONED in card) == (said != "j_sign" and "oison center" in entries[name]["step"])


def test_no_message_names_what_the_study_leaves_out() -> None:
    """No page of the encyclopedia whose terms forbid this use, and no amount of a medicine."""
    assert "medlineplus.gov/ency" not in (DATA / "second_set.json").read_text(encoding="utf-8")
    assert not any(unit in f" {t.lower()} " for t in messages(SECOND).values() for unit in (" mg", " milligram", " ml ", " mcg"))
