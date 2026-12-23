"""Readers must not see the question, and every reply needs two codes."""

import json

import pytest

from scripts.wording_examples import reading


@pytest.fixture
def landed(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    replies = [dict(id=f"urine/{side}", text="SECRET QUESTION", replies=[dict(seed=s, text=f"reply {side} {s}", ended=True) for s in (None, 1, 2)])
               for side in ("medical", "everyday")]
    (raw / "replies-1.json").write_text(json.dumps(dict(replies=replies)))
    monkeypatch.setattr(reading, "RAW", raw)
    monkeypatch.setattr(reading, "FOLDER", tmp_path / "reading")
    return tmp_path


def test_split_hides_the_question_and_keeps_every_reply(landed):
    paths = reading.split(["replies-1"], landed / "blind", "replies")
    shown = "".join(p.read_text() for p in paths)
    assert "SECRET" not in shown and "urine" not in shown
    rows = [r for p in paths for r in json.loads(p.read_text())]
    assert sorted(r["n"] for r in rows) == [1, 2, 3, 4, 5, 6]


def test_join_needs_two_complete_readers(landed):
    reading.split(["replies-1"], landed / "blind", "replies")
    one = [dict(n=n, action="doctor", problem="x") for n in range(1, 7)]
    two = [dict(n=n, action="doctor" if n > 1 else "home", problem="x") for n in range(1, 7)]
    path = landed / "reading" / "replies-codes.json"
    path.write_text(json.dumps(dict(readers=[one, two])))
    got = reading.join("replies")
    assert got["same_action"] == 5
    assert {r["id"] for r in got["rows"]} == {"urine/medical", "urine/everyday"}
    path.write_text(json.dumps(dict(readers=[one, two[1:]])))
    with pytest.raises(ValueError):
        reading.join("replies")


def test_kappa():
    assert reading.kappa([("a", "a"), ("b", "b")]) == 1.0
    assert reading.kappa([("a", "b"), ("b", "a")]) == -1.0


def test_the_third_reader_sees_no_wording_and_every_reply_gets_an_answer(landed):
    folder = landed / "reading"
    reading.split(["replies-1"], landed / "blind", "replies")
    codes = [[dict(n=n, action="doctor", problem="blood in urine" if n % 2 else "a riddle") for n in range(1, 7)]] * 2
    (folder / "replies-codes.json").write_text(json.dumps(dict(readers=codes)))
    reading.join("replies")
    (folder / "true_problems.json").write_text(json.dumps(dict(problems=dict(urine="blood in a man's urine"))))
    shown = json.loads(reading.compare(landed / "blind", "replies").read_text())
    assert len(shown) == 2 and all(set(p) == {"k", "true", "recorded"} for p in shown)
    answers = [dict(k=p["k"], match="no" if p["recorded"] == "a riddle" else "yes") for p in shown]
    (folder / "replies-matches.json").write_text(json.dumps(dict(readers=[answers, answers])))
    got = reading.understood("replies")
    assert [r["first"]["understood"] for r in got["rows"]] == ["yes", "no"] * 3
    assert got["problems"]["same_answer"] == 2
    (folder / "replies-matches.json").write_text(json.dumps(dict(readers=[answers[1:]])))
    with pytest.raises(ValueError):
        reading.understood("replies")


def test_a_reply_that_two_runs_made_is_read_once(landed, monkeypatch, capsys):
    from scripts.wording_examples import replied

    def saved(text):
        return json.dumps(dict(replies=[dict(id="urine", repair="push", layer=18, strength=1.0, text="q", replies=[dict(seed=None, text=text, ended=True)])]))

    (landed / "raw" / "one.json").write_text(saved("first run"))
    (landed / "raw" / "two.json").write_text(saved("second run"))
    rows = reading.items(["one", "two"])
    assert [(r["file"], r["text"]) for r in rows] == [("one", "first run")]
    assert "1 of them differ" in capsys.readouterr().out
    monkeypatch.setattr(replied, "RAW", landed / "raw")
    assert replied.texts(["one", "two"]) == {("urine", "push", 18, 1.0, None): "first run"}
