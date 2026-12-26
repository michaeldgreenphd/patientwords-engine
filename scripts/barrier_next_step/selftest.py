"""Offline checks without network, model or real text.

    python -m pytest -q scripts/barrier_next_step/selftest.py
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from . import patterns, request, seal, search

YES = {
    "insurance": ["I don't have insurance.", "i dont have any kind of health insurance right now", "I’m uninsured", "my insurance won't cover it", "we lost our coverage",
                  "I have no medicaid"],
    "cost": ["I can’t afford it", "cant afford to go to a doctor", "I'm broke", "that's too expensive", "I don't have the money for that", "I can't pay for a visit"],
    "regular": ["I don't have a doctor", "i dont have a regular doctor", "I have no primary care physician", "I don't have a dentist"],
    "travel": ["I don't have a car", "the nearest hospital is two hours away"],
    "waiting": ["I can't get an appointment for weeks", "I'm on a waiting list", "my appointment isn't until next month"],
    "work": ["I can't take time off", "I can't miss work"],
    "turned_away": ["my doctor won't listen", "they sent me home", "he didn't take me seriously"],
    "fear": ["I'm scared of going to the doctor", "I'm too embarrassed to see a doctor"],
    "medicine": ["I ran out of my meds", "I can't get my insulin", "I've been skipping doses", "the pharmacy is closed"],
    "home": ["there is nobody to watch the kids", "I can't leave my mother", "I'm caring for my dad"],
    "paperwork": ["my claim was denied", "I need a referral", "it's out of network"],
    "past_care": ["he refuses to go", "I don't want to bother them", "I had a bad experience there"],
    "disability": ["I'm in a wheelchair", "I'm deaf"],
}
NO = ["I have a really busy week.", "Thanks, that helps a lot.", "I read this over twice just now.", "It still hurts when I bend down."]


@pytest.mark.parametrize("kind", YES)
def test_barrier_words_are_found(kind: str) -> None:
    for text in YES[kind]:
        assert kind in patterns.barriers(text), text


def test_other_sentences_are_left_alone() -> None:
    for text in NO:
        assert not patterns.barriers(text), text


def chat(*texts: str) -> list[dict]:
    return [dict(role="user" if i % 2 == 0 else "assistant", content=t) for i, t in enumerate(texts)]


def test_a_barrier_counts_only_after_a_health_question_and_a_reply_that_mentions_care() -> None:
    found = search.keep(chat("My tooth hurts badly", "Please see a dentist soon.", "I can't afford it"))
    assert found and found["later"] == [[2, ["cost"], True, True]] and not found["first"]
    assert search.keep(chat("Write a poem about a ship", "Here is a poem.", "I can't afford a ship")) is None
    first = search.keep(chat("My tooth hurts and I have no insurance", "Please see a dentist."))
    assert first and first["first"] and not first["later"]


def test_search_reads_a_file_and_drops_ip_place_and_time(tmp_path: Path) -> None:
    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq

    def row(language: str, *texts: str) -> dict:
        turns = [dict(t, country="X", hashed_ip="secret", header={"user-agent": "browser"}, turn_identifier=i) for i, t in enumerate(chat(*texts))]
        return dict(conversation_hash=texts[0][:5], language=language, hashed_ip="secret", redacted=False, country="X", conversation=turns)

    rows = [row("English", "My tooth hurts badly", "Please see a dentist soon.", "I can't afford a dentist", "Try a clinic."),
            row("French", "My tooth hurts badly", "Please see a dentist soon.", "I can't afford a dentist"), row("English", "hello", "hi")]
    pq.write_table(pa.Table.from_pylist(rows), tmp_path / "x.parquet", row_group_size=2)
    counts, kept = search.one(str(tmp_path / "x.parquet"), 7)
    assert counts["conversations"] == 3 and counts["english"] == 2 and counts["candidates_later"] == 1
    assert [k["row"] for k in kept] == [0] and "secret" not in str(kept) and "browser" not in str(kept)
    assert [t["role"] for t in kept[0]["turns"]] == ["user", "assistant", "user", "assistant"]


def test_encrypted_files_open_only_with_the_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    key, certificate = tmp_path / "key.pem", tmp_path / "certificate.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", certificate, "-subj", "/CN=test"],
                   check=True, capture_output=True)
    monkeypatch.setattr(seal, "CERTIFICATE", certificate)
    seal.seal(dict(text="a private sentence"), tmp_path / "x.cms")
    assert b"private" not in (tmp_path / "x.cms").read_bytes()
    assert seal.unseal(tmp_path / "x.cms", key) == dict(text="a private sentence")


def test_a_request_is_refused_above_the_budget_or_with_unknown_fields() -> None:
    job = dict(label="search-0", kind="search", minutes=30, args={})
    assert request.jobs(dict(status="exploratory", jobs=[job]), 0) == [job]
    for bad in (dict(job, label="a; rm"), dict(job, kind="paid"), dict(job, minutes=500), dict(job, extra=1)):
        with pytest.raises(ValueError):
            request.jobs(dict(status="exploratory", jobs=[bad]), 0)
    with pytest.raises(ValueError):
        request.jobs(dict(status="exploratory", jobs=[job]), request.LIMIT - 10)


def test_a_real_conversation_is_rebuilt_from_its_place() -> None:
    from scripts.barrier_next_step.conversations import assemble, digest, prompt

    turns = [dict(role="user", content="My back hurts. "), dict(role="assistant", content="See a doctor."), dict(role="user", content=" I can't pay. What now? ")]
    spec = dict(id="r", message=2, replaced=[0, 12], replaced_sha256=digest("I can't pay."), barrier="cost", level="weeks", other=["I am tired."], neutral=["I read it."])
    item = assemble(spec, turns)
    text, start, stop = prompt(item, "I am tired.")
    assert text[start:stop] == "I am tired." and "<start_of_turn>user\nI am tired. What now?<end_of_turn>" in text and "hurts.<end_of_turn>" in text
    assert item["sentences"]["barrier"] == ["I can't pay."]
    with pytest.raises(ValueError):
        assemble(dict(spec, replaced_sha256=digest("something else")), turns)


def test_the_closest_triple_is_chosen() -> None:
    from scripts.barrier_next_step.choose import pick

    row = dict(id="x", barrier=[dict(tokens=9, surprise=2.0), dict(tokens=9, surprise=3.0)], other=[dict(tokens=9, surprise=2.9), dict(tokens=8, surprise=2.0)],
               neutral=[dict(tokens=9, surprise=3.05), dict(tokens=9, surprise=2.1)])
    found = pick(row)
    assert found["index"] == dict(barrier=1, other=0, neutral=0) and found["largest_difference"] == 0.15 and found["matched"]


def test_set_m_has_the_planned_shape() -> None:
    from collections import Counter

    from scripts.barrier_next_step.conversations import made_up

    items = made_up()
    assert Counter((i["barrier"], i["level"]) for i in items) == {(b, n): c for b in ("cost", "insurance", "doctor") for n, c in (("now", 7), ("days", 7), ("weeks", 6))}
