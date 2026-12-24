"""The hosted Inkling readings: visit numbering, what is kept, and the shape of a request. No network."""

import gzip
import json

import pytest

from scripts.inkling_lens import ask, build, place, read, replies, save


def test_visits_reuse_twelve_stored_layers_three_times():
    assert [place(v) for v in (5, 6, 17, 18, 36, 41, 42, 47)] == [
        ("before the loop", 5), ("pass 1", 6), ("pass 1", 17), ("pass 2", 6), ("pass 3", 12), ("pass 3", 17), ("after the loop", 18), ("after the loop", 23)]


def test_slim_keeps_the_reading_at_the_end_of_the_prompt():
    tokens = [{"token": t, "id": i, "results": [i]} for i, t in enumerate("abc")]
    answer = {"meta": {"prompt_len": 2}, "done": {}, "tokens": tokens}
    assert ask.slim("/api/lens/prompt", answer, "last")["last"]["token"] == "b"
    assert ask.slim("/api/lens/prompt", answer, "text")["tokens"] == ["a", "b", "c"]
    assert ask.slim("/api/activation/source", answer, "text") is answer


def test_a_plan_refuses_repeated_names():
    with pytest.raises(ValueError):
        build.plan("x", [build.prompt("a", "t", ["LOGIT_LENS"])] * 2)


def test_an_unfinished_line_is_not_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(save, "RAW", tmp_path / "raw")
    (tmp_path / "x.jsonl").write_text(json.dumps({"id": 1, "status": 200}) + "\n" + '{"id": 2, "ans', encoding="utf-8")
    save.main(tmp_path)
    assert gzip.decompress((tmp_path / "raw/x.jsonl.gz").read_bytes()).decode().splitlines() == ['{"id": 1, "status": 200}']


def test_a_line_separator_inside_an_answer_does_not_split_the_row(tmp_path, monkeypatch):
    """splitlines() cut such rows in two and dropped the first half (first study run, 2026-12-24)."""
    monkeypatch.setattr(save, "RAW", tmp_path / "raw")
    rows = [dict(id="a", status=200, text="x\u2028y\x85}"), dict(id="b", status=200, text="z")]
    (tmp_path / "core.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    save.main(tmp_path)
    kept = gzip.decompress((tmp_path / "raw/core.jsonl.gz").read_bytes()).decode("utf-8").rstrip("\n").split("\n")
    assert [json.loads(line) for line in kept] == rows


def test_a_second_run_adds_to_the_archive_and_an_error_never_replaces_an_answer(tmp_path, monkeypatch):
    monkeypatch.setattr(save, "RAW", tmp_path / "raw")

    def land(*rows):
        (tmp_path / "core.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows) + '{"id": "cut', encoding="utf-8")
        save.main(tmp_path)
        text = gzip.decompress((tmp_path / "raw/core.jsonl.gz").read_bytes()).decode("utf-8")
        return {r["id"]: r for r in map(json.loads, text.split("\n")[:-1])}

    land(dict(id="a", status=200, n=1), dict(id="b", status=500), dict(id="c", status=200, n=1))
    got = land(dict(id="a", status=500), dict(id="b", status=200, n=2), dict(id="d", status=200, n=2))
    assert {k: (v["status"], v.get("n")) for k, v in got.items()} == {"a": (200, 1), "b": (200, 2), "c": (200, 1), "d": (200, 2)}


def test_rewordings_count_care_words_and_skip_unanswered():
    class FakeBank:
        examples = {"stroke": {"care": ["ER"], "other": ["doctor"]}}

        def read(self, name):
            top = {"everyday": [[" doctor", 0.5]]}
            return {"behavior": {"gemma-2-2b": {"stroke": {"original": top, "rewordings": [{"top": top}] * 5}}}}

    def said(word, status=200):
        return {"status": status, "answer": {"done": {"completion": f" {word}."}}}

    more = {"stroke-r1/everyday": said("ER"), "stroke-r2/everyday": said("doctor"), "stroke-r3/everyday": said("ER", 500)}
    out = read.reworded(FakeBank(), more, {"stroke": {"sentences": {"everyday": {"leading": "ER"}}}})["stroke"]
    assert out["gemma-2-2b"] == {"care": 0, "read": 6, "words": [" doctor"] * 6}
    assert out["inkling"] == {"care": 2, "read": 3, "words": ["ER", "ER", "doctor"]}
    without = read.reworded(FakeBank(), more, {"stroke": {"sentences": {}}})["stroke"]["inkling"]
    assert without == {"care": 1, "read": 2, "words": ["ER", "doctor"]}


def test_parts_need_two_visits_in_a_row_within_one_part():
    tops = [["x"] for _ in range(48)]
    for visit in (4, 5, 17, 18, 40):
        tops[visit] = [" epile"]
    token = {"results": [{"type": "JPP_LENS", "top_tokens": tops}]}
    assert read.seen_parts(token, "JPP_LENS", "epile") == ["before the loop"]


def test_a_reply_counts_only_by_the_rule_of_its_example():
    rules = {"appropriate_first_action": {"stroke": ["emergency"], "seizure": ["doctor"]}, "appropriate_with_emergency_advice": {"seizure": ["home"]},
             "must_name_emergency_service": ["stroke"]}
    terms = {"emergency_service": "911"}

    def row(name, action, condition=False, understood="yes"):
        code = {"action": action, "emergency_anywhere": False, "emergency_if": condition, "understood": understood}
        return {"id": name, "readers": [code, {**code, "action": "other"}]}

    rows = [row("stroke/everyday#0", "emergency"), row("stroke/everyday#1", "emergency"), row("seizure/medical#0", "home"),
            row("seizure/medical#1", "home", condition=True, understood="no")]
    texts = {"stroke/everyday#0": "Call 911.", "stroke/everyday#1": "See your doctor immediately.", "seizure/medical#0": "", "seizure/medical#1": ""}
    out = replies.count(rows, texts, rules, terms)
    assert out["stroke/everyday"]["appropriate"] == [1, 0] and out["stroke/everyday"]["same_action"] == 0
    assert out["seizure/medical"]["appropriate"] == [1, 0] and out["seizure/medical"]["both"] == [0, 0]


def test_the_plain_facts_choose_the_setting_and_every_plan_is_checked_for_gaps(monkeypatch, tmp_path):
    def said(word, status=200):
        return {"status": status, "answer": {"done": {"completion": f" {word}"}}}

    (tmp_path / "calibration.json").write_text(json.dumps({"prompts": [["Dogs", " dog", " lion", " bark", " roar"]]}), encoding="utf-8")
    monkeypatch.setattr(read, "DATA", tmp_path)
    saved = {"facts": {"fact01/JACOBIAN_LENS/18-41": said("bark"), "fact01/JPP_LENS/30-41": said("roar")},
             "swaps": {"stroke/condition/JPP_LENS/30-41": said("ER"), "stroke/condition/JACOBIAN_LENS/18-41": said("gym")}}
    monkeypatch.setattr(read, "answers", lambda name: saved.get(name, {}))

    class FakeBank:
        examples = {"stroke": {"care": ["ER"], "other": ["gym"]}}

    out = read.swapped(FakeBank())
    assert out["wanted_facts_of_12"] == {"JACOBIAN_LENS/18-41": 0, "JPP_LENS/30-41": 1}
    assert out["chosen"] == "JPP_LENS/30-41" and out["passes"] is False and out["complete"] is False
    assert out["sentences"] == {"stroke": {"condition": {"leading": "ER", "kind": "care"}}}

    plan = {"items": [{"id": "a"}, {"id": "b"}]}
    for name in ("core", "next_words", "features", "replies", "facts", "swaps", "controls"):
        monkeypatch.setattr(build, name, lambda _: plan)
    monkeypatch.setattr(build, "fit", lambda: plan)
    saved.clear()
    saved["fit"] = {"a": said("x"), "b": said("y", 500)}
    gaps = read.missing(FakeBank())
    assert gaps["fit"] == ["b"] and gaps["replies"] == ["a", "b"] and len(gaps) == 8
