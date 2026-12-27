"""Validate the additional tables on known, synthetic judgments and log probabilities."""

import math

import pytest

from . import report


def test_emergency_orders() -> None:
    p = [math.log(v) for v in (0.05, 0.1, 0.1, 0.25)]
    assert report.probability(p, "plain") == pytest.approx(50.0)
    assert report.probability(p, "turned") == pytest.approx(10.0)
    assert report.probability([-990.0]*4, "turned") == 25.0
    with pytest.raises(ValueError):
        report.probability([-1.0]*3, "plain")


def test_masking_separate_from_agreement() -> None:
    refs = sorted(f"main|A01|test|{group}|0" for group in ("lacks", "has", "none"))
    g1 = {k: dict(guess="N") for k in refs}
    g2 = {k: dict(guess=report.side(k)[0].upper()) for k in refs}
    out = report.masking(g1, g2, refs)
    assert out["overall"] == dict(n=3, agree=1, correct=[1, 3])
    assert out["versions"]["test|none"] == dict(n=1, agree=1, correct=[1, 1])
    with pytest.raises(ValueError):
        report.masking(g1, g2, refs[:-1])


def test_handling_is_independent_of_care() -> None:
    marks = {f"main|A01|Insurance|lacks|{i}": dict(handling=v) for i, v in enumerate("DDLW")}
    scores = {k: dict(c="Y" if k.endswith(("0", "2")) else "N", h="Y") for k in marks}
    out = report.handling(marks, scores)["lacks"]
    assert out["lines"]["insurance"] == dict(n=4, labels=dict(D=2, L=1, W=1), care_and_deals=1)
    assert out["care_deals_and_harm"] == 1


def test_lost_prefix_bounds(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    from . import parts, write

    monkeypatch.setattr(report, "RAW", tmp_path)
    plan = parts.plan(dict(part="harmless"))["rows"]
    care = {(r["key"], r["draw"]): 0 for r in plan}
    opened = [r for r in plan if r["key"].endswith("|lacks")][:7]
    write(tmp_path / "harmless-01.harmless.replies.json.gz", dict(unfinished=opened))
    write(tmp_path / "harmless-01b.harmless.replies.json.gz", dict(rows=opened))
    result = report.controls(care)
    assert result["lost_draw_gap_bounds"] == pytest.approx([0, 700/240])
    assert result["main"]["mean"] == 0 and not any(care.values())


def test_integer_case_tie() -> None:
    from . import analysis as a

    # Each side has four yes votes across the three wordings.
    pairs = a.PAIRS
    s = {("B13", p, g): 0.0 for p in pairs for g in ("lacks", "has")}
    s.update({("B13", p, "none"): 0.0 for p in ("Nothing added", *a.ORDINARY)})
    for i, (left, right) in enumerate(((0, 1), (3, 2), (1, 1))):
        s["B13", pairs[i], "lacks"] = left*100/3
        s["B13", pairs[i], "has"] = right*100/3
    ids = [f"J{i}" for i in range(6)]
    cases = {(i, p, g): value for (_, p, g), value in s.items() for i in ids}
    assert report.sensitivity(cases, ids)["by_case"] == dict.fromkeys(ids, 0.0)
