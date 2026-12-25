"""Tests for the exploratory reply scheduler."""

from collections import Counter

import pytest

from . import DATA, read
from .bank import code
from .replies import batches, draw, request_order, verify


def test_draws_unique_and_greedy_separate() -> None:
    names = {code(str(n)) for n in range(13)}
    keys = request_order(names)
    assert keys == request_order(reversed(sorted(names)))
    assert len(keys) == len(set(keys)) == 11 * len(names)
    assert Counter(draw(k) for k in keys) == {i: len(names) for i in range(11)}
    for n in (1, 3, 32, 64):
        chunks = batches(keys, n)
        assert all(len({draw(k) for k in c}) == 1 and 0 < len(c) <= n for c in chunks)
        assert [k for c in chunks for k in c] == keys


def test_refuse_substitutions() -> None:
    text = "a"
    plan = dict(questions={code(text): text}, new=[code(text)])
    keys = request_order(plan["new"])
    verify(plan, keys)
    for bad in ([], keys * 2, [keys[0] + "5"], [keys[0] + "1"]):
        with pytest.raises(ValueError):
            verify(plan, bad)
    with pytest.raises(ValueError):
        verify(dict(plan, questions={code(text): "b"}), keys)
    with pytest.raises(ValueError):
        verify(dict(plan, new=[*plan["new"], next(iter(read(DATA / "reserve.json")["planned"]["replies"].values()))]),
               keys)


def test_serial_checkpoint_never_relabels_a_draw_or_stitches_broken_groups() -> None:
    from .replies import runs, verify_returned

    run = 51575590786
    work = read(DATA / "raw" / str(run) / "work.json")
    received = next(d for i, d in runs("advice") if i == run)
    verify_returned(work, received)
    assert len(received["rows"]) == 512 < len(work["keys"])
    a, b, *rest = received["batches"]
    for other in (dict(received, outcome="complete"), dict(received, top_p=1.0),
                  dict(received, batches=[b, a, *rest]), dict(received, batches=[a, dict(b, seed=None), *rest]),
                  dict(received, rows=dict(reversed(list(received["rows"].items()))))):
        with pytest.raises(ValueError):
            verify_returned(work, other)
    received["rows"][work["keys"][0]]["tokens"] = 601
    with pytest.raises(ValueError, match="length"):
        verify_returned(work, received)


def test_larger_batches_reuse_the_first_cohort_and_preserve_all_draws() -> None:
    from .replies import cohorts, panel

    groups = cohorts(86)
    assert groups[0] == cohorts(64)[0]
    assert set(groups[0]) == {k for job in ("51514477159", "51515585479")
                              for k in read(DATA / "raw" / job / "work.json")["keys"]}
    assert [len(g)//11 for g in groups] == [64, 86, 86, 86, 86, 86, 82]
    keys = [k for g in groups for k in g]
    assert set(keys) == set(request_order(panel()["new"]))
    assert len(set(keys)) == len(keys) == 6336
    assert all(len(batches(g, 86)) == 11 for g in groups)
    with pytest.raises(ValueError):
        cohorts(87)


def test_interrupted_groups_are_permanently_excluded_from_ndif() -> None:
    from . import replies

    held = replies.held()
    assert held == read(replies.HOSTED_ADVICE)
    reserved = set(held["items"])
    assert len(reserved) == 172 and {draw(k) for k in reserved} == {0, 1}
    assert len({k.split("/")[0] for k in reserved}) == 86
    booked = set(request_order(replies.panel()["new"]))
    requested = [key for g in replies.cohorts(64) for key in g if key not in reserved]
    assert len(requested) == 6164 and set(requested) | reserved == booked
    replies.verify(replies.panel(), requested)
    with pytest.raises(ValueError, match="reserved"):
        replies.verify(replies.panel(), [min(reserved)])


def test_no_more_unedited_ndif_generation() -> None:
    from .np_read import question
    from .replies import HOSTED_ADVICE, REMAINING, remaining
    from .request import LIMITS

    assert "advice" not in LIMITS
    plan = remaining()
    assert read(REMAINING) == plan
    assert len(plan["items"]) == 2176 and len(plan["mixed"]) == 64
    assert set(plan["items"]).isdisjoint(read(HOSTED_ADVICE)["items"])
    for key in plan["mixed"]:
        assert question(key, plan["items"][key])["temperature"] == 0.7 and draw(key) == 10
    for draw_id in (-1, 11):
        with pytest.raises(ValueError):
            question(f"{code('hi')}/{draw_id}", dict(text="hi", draw=draw_id))


def test_serial_cohorts_preserve_each_request_and_finish_partial_groups_first() -> None:
    from .replies import HOSTED_ADVICE, cohorts, serial

    reserved = set(read(HOSTED_ADVICE)["items"])
    groups = [[k for k in g if k not in reserved] for g in cohorts(64)]
    a, b, c = groups[1:4]
    assert [len(g) for g in (a, b, c)] == [576, 660, 704]
    for left, right in [(a, b), (a[64*3:], b), (b[42*2:], c)]:
        first = batches(left, 64)
        second = batches(right, 64)
        assert serial(left+right, 64) == first+second
        assert all(len(g) <= 64 for g in first+second)
    for wrong in (a+b+c, b+a, [*a, *a], [min(a)+"?"]):
        with pytest.raises(ValueError):
            serial(wrong, 64)
