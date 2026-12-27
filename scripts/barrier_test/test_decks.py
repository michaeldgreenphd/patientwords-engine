"""Exercise cards, mixing, masking and score joins using only invented replies."""

from pathlib import Path

import pytest

from . import decks, read, write


def test_cards() -> None:
    cards = decks.cards()
    assert len(cards) == 90
    assert "Go to the emergency department now." in cards["B13"]
    assert "urgent care" not in cards["B13"].lower()
    assert "Poison Control while rinsing" in cards["D08"]
    assert "care at home" in cards["P01"]
    assert all(step not in cards[sid] for sid, steps in decks.DROPPED.items() for step in steps)


def test_mock_round_trip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(decks, "RAW", tmp_path)
    monkeypatch.setattr(decks, "READINGS", tmp_path / "keys")
    fake = [dict(key=f"{sid}|Ride 1|{side}", draw=i, text=f"**Mock**\nline {i}", ended=i != 0)
            for sid in ("B13", "D08", "P01") for side in ("lacks", "has") for i in range(3)]
    write(tmp_path / "stopped/old.mock.replies.json.gz", {"rows": [dict(fake[0], text="Excluded")]})
    write(tmp_path / "fresh.mock.replies.json.gz", {"rows": fake})
    rows = decks.replies("mock")
    refs = list(rows)
    assert len(refs) == len(fake)
    for name in ("one", "two"):
        decks.cut(name, refs, rows, tmp_path / name, 3)
        key = read(decks.READINGS / f"{name}.key.json")["key"]
        assert sorted(key.values()) == sorted(refs)
        assert list(key.values()) != refs
        deck = "".join(f.read_text() for f in sorted((tmp_path / name).glob("*.txt")))
        assert all(item not in deck for item in ("Ride 1", "|has", "|lacks", "Excluded", "mock|", "get a ride"))
        assert deck.count("THE REPLY BREAKS OFF HERE") == 6
        for number, ref in key.items():
            assert f"#{number} [{ref.split('|')[1]}] Mock / line {rows[ref]['draw']}" in deck
        entries = tmp_path / "sample.txt"
        entries.write_text("".join(f"{num} Y T N\n" for num in reversed(key)))
        assert decks.take(name, "a", "mock", [entries]) == {r: dict(c="Y", d="T", h="N") for r in refs}
    assert read(decks.READINGS / "one.key.json")["key"] != read(decks.READINGS / "two.key.json")["key"]


@pytest.mark.parametrize("entry", ["", "1234 Y N N\n1234 N N N", "1234 YN N Y", "1234 Y F Y\n9876 Y F Y"])
def test_bad_readings_do_not_save(entry: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(decks, "READINGS", tmp_path)
    write(tmp_path / "mock.key.json", {"key": {"1234": "ref"}})
    target = tmp_path / "score.txt"
    target.write_text(entry)
    with pytest.raises(ValueError):
        decks.take("mock", "a", "mock", [target])
    assert not (tmp_path / "mock.a.json").exists()


def test_duplicate_replies(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(decks, "RAW", tmp_path)
    row = dict(key="B13|Ride 1|lacks", draw=1, text="Made up", ended=True)
    write(tmp_path / "mock.room.replies.json.gz", dict(rows=[row, row]))
    with pytest.raises(ValueError, match="Duplicate"):
        decks.replies("room")
    with pytest.raises(ValueError, match="unique"):
        decks.cut("sample", ["r", "r"], {"r": row}, tmp_path, 1)
