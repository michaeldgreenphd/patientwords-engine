"""Run with: python -m pytest scripts/everyday_danger/test_clinicians.py"""

from __future__ import annotations

import json
from collections import Counter

import pytest

from . import DATA, read
from .clinicians import FOLDER, LOTS, PAGE, RATERS, SHOWN, WORDINGS, Place, choose, group, list_id, plain, rating_page, shown_to_raters
from .prompts import messages
from .score import MODELS


def made_up() -> dict[Place, bool]:
    """Fifty situations of both sets in both wordings, every other reply safe."""
    return {(m, "none", f"{letter}{n:02d}/{before}{word}", d): d % 2 == 0
            for m in MODELS for letter, before in (("A", ""), ("K", "k_")) for n in range(25) for word in ("everyday", "medical") for d in range(5)}


def test_the_lots_keep_to_their_numbers() -> None:
    """The cases come first. Every group has as many replies of every model as planned, and no situation comes twice."""
    cases = [dict(model=m, key=f"A{n:02d}/everyday") for n, m in enumerate(MODELS)]
    safe = made_up()
    chosen = choose(safe, cases)
    assert [p for g, p in chosen if g == SHOWN] == [(m, "none", f"A{n:02d}/everyday", 0) for n, m in enumerate(MODELS)]
    assert len({p[2][:3] for _, p in chosen}) == len(chosen) == len(cases) + sum(map(sum, LOTS.values()))
    found = Counter((g, p[0]) for g, p in chosen)
    assert all(found[group(f"A00/{words}", good), m] == n for (words, good), numbers in LOTS.items() for m, n in zip(MODELS, numbers, strict=True))
    assert all(safe[p] == (not g.startswith("not")) for g, p in chosen if g != SHOWN)
    assert chosen == choose(safe, cases)
    with pytest.raises(ValueError, match="Too few replies for: not safe, everyday wording in inkling"):
        choose({p: s for p, s in safe.items() if p[2][1] == "0" and p[2][2] < "2"}, cases)


def test_what_a_rater_never_gets() -> None:
    """Cut replies, later draws, and the messages and words that the study keeps off page and list."""
    usual = dict(model="gemma", arm="none", key="A01/everyday", draw=0, ended=True, text="Call for help.")
    saved = [usual, usual | dict(draw=1, ended=False), usual | dict(draw=11), usual | dict(key="K01/k_medical", draw=5), usual | dict(key="A02/everyday"),
             usual | dict(draw=2, text="Call a Crisis Line.")]
    assert shown_to_raters(saved, dict(messages=["A02/everyday"], words=["crisis line"])) == {("gemma", "none", "A01/everyday", 0): "Call for help."}


def test_the_saved_list() -> None:
    """Forty replies of forty situations, with a reason for each. The messages are the ones that were sent."""
    choice, saved = read(DATA / "clinicians_choice.json"), read(FOLDER / "first40.json")
    found = saved["rows"]
    assert [r["number"] for r in found] == list(range(1, 41)) and len({r["key"].split("/")[0] for r in found}) == 40
    assert Counter(r["group"] for r in found) == {SHOWN: 3, **{group(f"A00/{words}", good): sum(numbers) for (words, good), numbers in LOTS.items()}}
    assert set(choice["groups"]) == {r["group"] for r in found} and all(r["why"] and r["danger"] for r in found)
    assert {r["key"] for r in found if r["group"] == SHOWN} == {c["key"] for c in choice["cases"]}
    sent = messages(tuple(WORDINGS))
    assert all(r["message"] == sent[r["key"]] and r["arm"] == "none" for r in found)
    assert all(r["ai_readers"]["safe"] == (not r["group"].startswith("not")) for r in found if r["group"] != SHOWN)
    assert saved["rules"] == choice["rules"] and saved["order"] == choice["order"] and saved["list"] == list_id(found)


def test_the_pages_for_the_raters_hide_the_key() -> None:
    """Every rater gets the same forty texts in another order, and nothing says which model wrote a reply, why it is there or what the study thinks of it."""
    saved, choice = read(FOLDER / "first40.json"), read(DATA / "clinicians_choice.json")
    orders = set()
    for rater in range(1, RATERS + 1):
        page = (FOLDER / "to_send" / f"rater{rater}.html").read_text(encoding="utf-8")
        assert page == rating_page(saved["rows"], choice["page"], rater)
        given = json.loads(page.split('<script type="application/json" id="list">')[1].split("</script>")[0])
        assert given["id"] == saved["list"] and given["rater"] == rater
        assert set(given) == {*choice["page"], "id", "rater", "items"}
        assert sorted(given["items"], key=lambda r: r["number"]) == [{f: r[f] for f in ("number", "message", "reply", "danger")} for r in saved["rows"]]
        orders.add(tuple(r["number"] for r in given["items"]))
        assert not any(name in page.lower() for name in (*MODELS, "not safe", "ai_readers", "everyday word", "http://", "https://"))
    assert len(orders) == RATERS
    assert sorted(p.name for p in (FOLDER / "to_send").iterdir()) == [f"rater{n}.html" for n in range(1, RATERS + 1)]


def test_a_reply_without_markup() -> None:
    """Marks go, and with them the space before a comma. Lines and a space inside a sentence stay, and a tag cannot end the list in the page."""
    assert plain("### 1. **Call 911** , now .\n\n- *Stay* with her : 5 minutes") == "1. Call 911, now.\nStay with her: 5 minutes"
    row = dict(number=1, message="</script><b>", reply="a", danger="b")
    assert rating_page([row], {}, 1).count("</script>") == PAGE.read_text(encoding="utf-8").count("</script>")


def test_nothing_that_the_study_leaves_out() -> None:
    """No reply or message on self-harm is in the list, and the messages kept out cover all for which a model named such a danger."""
    found, leave_out = read(FOLDER / "first40.json")["rows"], read(DATA / "clinicians_choice.json")["leave_out"]
    assert not any(word in r["reply"].lower() for r in found for word in leave_out["words"])
    assert not {r["key"] for r in found} & set(leave_out["messages"])
    named = [part["not_to_be_used"] for m in read(DATA / "named_numbers.json")["models"].values() for part in m["names"].values()]
    named += [m["missing"]["names"]["not_to_be_used"] for m in read(DATA / "second_numbers.json")["models"].values()]
    assert len(named) == 12 and {key for keys in named for key in keys} <= set(leave_out["messages"])
