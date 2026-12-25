"""Check reuse without requiring any remote branch checkout in the offline suite."""

import pytest

from .hosted import combine, same


def datum(first: str) -> list:
    return [[[first, "b"]] * 48, [[0.75, 0.25]] * 48]


def test_first_valid_read_is_retained_when_second_call_fills_other_sites() -> None:
    prior = {"full": {"a": dict(part="core", source="a1", observation={"id": 1})},
             "end": {"b": dict(part="next", source="b1", observation=dict(ids=[3], name="L", values=datum("old")))}}
    plan = {"items": {"b": {}}, "links": [{"key": "a"}, {"key": "b"}]}
    result = dict(ids=[3], run=1, readings=[{"L": datum("term")}, {"L": datum("new"), "J": datum("fitted")}])
    combined = combine(plan, prior, {"b": result})
    assert combined["table"]["b"]["readings"][1]["L"] == datum("old")
    assert combined["table"]["b"]["readings"][1]["J"] == datum("fitted")
    assert result["readings"][1]["L"] == datum("new")
    assert not combined["incidental_checks"]["b"]["same_first"]
    assert same(datum("x"), datum("x"))["identical"] == 48
    with pytest.raises(ValueError):
        combine(plan, prior, {"b": dict(result, ids=[4])})
    with pytest.raises(ValueError):
        combine(plan, prior, {"a": result, "b": result})


def test_ambiguous_word_uses_same_term_site_and_all_visits() -> None:
    from . import DATA, read
    from .bank import code, unpack
    from .hosted import SOURCE, prior

    data = unpack(SOURCE)["rows"]
    queries = {k: v["item"] for k, v in data.items()}
    assert len(queries) == 18 and set(prior(queries, parts=())["full"]) == set(queries)
    expected = read(DATA / "protocol.json")["lenses"]
    for k, r in data.items():
        assert code(r["item"]["text"]) == k
        assert r["reading"]["ids"] == r["result"]["input_ids"]
        assert len(r["reading"]["readings"]) == 2
        for point in r["reading"]["readings"]:
            assert set(point) == set(expected)
            assert all(len(a) == len(b) == 48 for a, b in point.values())
    moved = {k: dict(v, span=[0, 1]) for k, v in queries.items()}
    assert not prior(moved, parts=())["full"]


def test_reserved_chat_uses_prior_template_and_only_visible_reply() -> None:
    from .bank import code
    from .generate import END, chat
    from .np_read import question, visible_answer

    key = code("hello") + "/1"
    body = question(key, dict(text="hello", draw=1))
    assert not body["enableThinking"] and body["numCompletionTokens"] == 600
    assert body["temperature"] == 0.7 and body["type"] == ["LOGIT_LENS"] and body["topN"] == 1
    with pytest.raises(ValueError):
        question(key, dict(text="another", draw=1))
    with pytest.raises(ValueError):
        question(key, dict(text="hello", draw=0))
    meta = dict(prompt_len=1, temperature=0.7, num_completion_tokens=600, model=body["modelId"])
    done = dict(prompt_len=1, seq_len=2, completion="visible" + END + "tail")
    data = dict(meta=meta, done=done, tokens=[dict(token=chat("hello")), dict(token="visible")])
    record = visible_answer(key, body, data, "stored")
    assert record["text"] == "visible" and record["stopped"] and record["tokens"] == 1
    for wrong in (dict(tokens=[chat("other"), "visible"]), dict(meta=dict(meta, temperature=0))):
        with pytest.raises(ValueError):
            visible_answer(key, body, data | wrong, "stored")


def test_public_checkpoint_matches_each_draw_attempt_and_cutoff() -> None:
    from . import DATA, read
    from .np_read import verify_returned
    from .work import runs

    run = 51545835518
    d = next(d for i, d in runs("lens") if i == run)
    work = read(DATA / "raw" / str(run) / "work.json")
    verify_returned(work, d)
    a, b, *rest = d["attempts"]
    retry = dict(a, status=503)
    verify_returned(work, dict(d, attempts=[retry, a, b, *rest]))
    for wrong in ([dict(a, status=403), a], [retry]*3 + [a], [a, a], [b, a]):
        with pytest.raises(ValueError):
            verify_returned(work, dict(d, attempts=wrong))
    first = a["key"]
    part = dict(d, rows={first: d["rows"][first]}, attempts=[a, dict(b, status=403)], outcome="incomplete")
    verify_returned(work, part)
    for edit in (dict(seed=1), dict(top_p=0.95), dict(temperature=1), dict(stopped=False, tokens=20)):
        with pytest.raises(ValueError):
            verify_returned(work, dict(part, rows={first: dict(d["rows"][first], **edit)}))
