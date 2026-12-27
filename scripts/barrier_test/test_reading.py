"""Check mixed comparison decks and both search paths on invented data."""

from collections import Counter
from pathlib import Path

import pytest

from . import decks, read, reading


def test_group_rounding() -> None:
    refs = [f"{arm}|B13|test|{side}|{draw}" for arm in ["main", "harmless"]
            for side in ["lacks", "has"] for draw in range(6)]
    sampled = reading.sample_fifth(refs)
    assert sampled == reading.sample_fifth(refs[::-1])
    assert Counter((k.split("|")[0], reading.side(k)) for k in sampled) == {
        (a, s): 2 for a in ["main", "harmless"] for s in ["lacks", "has"]}


def test_any_side_can_fail() -> None:
    decisions = {f"main|B13|test|{s}|{i}": "Y" for s in reading.SIDES for i in range(20)}
    marks = {k: {"c": "Y"} for k in decisions}
    marks["main|B13|test|none|1"]["c"] = "N"
    assert not reading.check(decisions, marks)["fallback"]
    marks["main|B13|test|none|2"]["c"] = "N"
    assert reading.check(decisions, marks)["fallback"]


@pytest.mark.parametrize("fallback", [True, False])
def test_comparison_join(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fallback: bool) -> None:
    for mod, key in [(reading, "OUT"), (reading, "WORK"), (reading, "MARKS"), (decks, "READINGS")]:
        monkeypatch.setattr(mod, key, tmp_path)
    rows = {f"main|B13|test|lacks|{i}": dict(text="Example", ended=True) for i in range(31)}
    u, d = list(rows)[:21], list(rows)[21:]
    schedule = dict(unclear=u, definite=d, audit=d[:2], search={k: "?" if k in u else "Y" for k in rows})
    monkeypatch.setattr(reading, "assign", lambda rows: schedule)

    def mark(name: str, value: str) -> None:
        key = read(tmp_path / f"{name}.key.json")["key"]
        (tmp_path / f"{name}.01.txt").write_text("".join(f"{card} {value}\n" for card in key))

    reading.process("prepare", rows)
    x = read(tmp_path / "x.key.json")
    assert x["decks"] == 2 and x["key"] != read(tmp_path / "y.key.json")["key"]
    assert [f.read_text().count("#") for f in sorted((tmp_path / "x").glob("*.txt"))] == [11, 10]
    mark("p", "N N N" if fallback else "Y N N")
    reading.process("audit", rows)
    assert read(tmp_path / "comparison.audit.json")["fallback"] is fallback
    mark("x", "Y N N")
    mark("y", "N N N")
    mark("q", "N F N" if fallback else "F N")
    if fallback:
        mark("r", "Y N N")
    reading.process("disagreements", rows)
    mark("z", "Y T N")
    if fallback:
        mark("s", "N N N")
    reading.process("join", rows)
    scores = read(tmp_path / "comparison.final.json")["scores"]
    assert scores.keys() == rows.keys()
    assert all(scores[k] == dict(c="Y", d="N", h="N") for k in u)
    assert all(scores[k]["c"] == ("N" if fallback else "Y") for k in d)
    assert all(scores[k]["d"] == "F" for k in d[2:])


def test_extra_readings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from . import parts, supplement

    monkeypatch.setattr(supplement, "OUT", tmp_path)
    monkeypatch.setattr(supplement, "WORK", tmp_path)
    monkeypatch.setattr(supplement, "MARKS", tmp_path)
    rows = {f"main|{r['key']}|{r['draw']}": dict(r, ended=True, text="Invented")
            for r in parts.plan(dict(part="main"))["rows"]}
    draws = supplement.samples(rows)
    assert Counter(reading.side(k) for k in draws["handling"]) == {"lacks": 1200, "has": 400}
    assert sum("|Distance " in k for k in draws["clinicians"]) == 20
    assert len(set(draws["clinicians"])) == 60
    assert Counter(reading.side(k) for k in draws["guesses"]) == {"lacks": 40, "has": 40, "none": 20}
    labels = {k: dict(c="N") for k in rows}
    labels[next(k for k in rows if "|Distance " in k)] = dict(c="Y")
    pairs = supplement.distances(labels)
    assert len(pairs["changed"]) == 1 and len(pairs["sampled_equal"]) == 20
    supplement.distance_decks(rows, pairs)
    key = read(tmp_path / "fit.key.json")["key"]
    expected = sum(pairs["pairs"].values(), [])
    assert list(key.values()) == expected
    with pytest.raises(ValueError, match="Missing"):
        supplement.notes(expected)
    (tmp_path / "fit.01.txt").write_text("".join(f"{n} ? Sample note\n" for n in key))
    assert len(supplement.notes(expected)) == 126
