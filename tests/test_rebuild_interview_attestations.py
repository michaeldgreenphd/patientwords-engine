"""Tests for scripts/rebuild_interview_attestations.py and the committed index.

Every interview here is synthetic, written for this test. No text from the
"Your thoughts on AI" release is used, because this repository is public and
the committed index holds ids and offsets only. Synthetic terms only: no
medical vocabulary in this file (AGENTS.md: medical vocabulary belongs in JSON).
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import rebuild_interview_attestations as rb  # noqa: E402

INDEX_PATH = ROOT / "data" / "interview_attestations.draft.json"
ENTRY_KEYS = {
    "row_id", "interview_id", "language", "country", "content_warnings", "turn_idx", "question_idx",
    "turn_sha256", "span_start", "span_end", "term_start", "term_end", "term_label", "clinical_meaning",
    "cui", "equivalence", "clinical_swap", "clinical_swap_reason", "population_note", "sensitivity", "use_note",
}

LONG = ("Before the market opened we waited outside in the cold for a good while and talked about "
        "the buses, the price of bread, the football and the new bridge, and then my aunt said her "
        "kettle was acting up again so we went in first, and the clerk took her straight through to "
        "the back room where they keep the spare parts, which took about twenty minutes in all.")
SYNTHETIC = [
    {"id": "t-0001", "country": "US", "language": "en", "content_warnings": [], "turns": [
        {"idx": 1, "role": "assistant", "text": "What do you use AI for?"},
        {"idx": 2, "role": "user", "text": "Mostly recipes."},
        {"idx": 3, "role": "assistant", "text": "Any garden questions?"},
        {"idx": 4, "role": "user", "text": "Yes. Gardening runs in my family. I ask about soil."},
        # U+2028 is valid inside a JSON string but splits a line for str.splitlines().
        {"idx": 5, "role": "assistant", "text": "Thank you." + chr(0x2028) + "Bye."},
    ]},
    {"id": "t-0002", "country": "JP", "language": "ja", "content_warnings": ["example warning"], "turns": [
        {"idx": 1, "role": "assistant", "text": "Tell me more."},
        {"idx": 2, "role": "user", "text": LONG},
        {"idx": 3, "role": "assistant", "text": "And then?"},
        {"idx": 4, "role": "user", "text": "仕事が多い。雨が強い。寝る。"},
    ]},
    {"id": "t-unused", "country": "GB", "language": "en", "content_warnings": [], "turns": [
        {"idx": 1, "role": "assistant", "text": "Hello."}, {"idx": 2, "role": "user", "text": "Hi."},
    ]},
]


def entry_for(rid: str, record: dict[str, Any], turn_idx: int, term: str, swap: str | None) -> dict[str, Any]:
    """An index entry pointing at `term` in a synthetic turn."""
    text = next(t["text"] for t in record["turns"] if t["idx"] == turn_idx)
    start = text.index(term)
    return {
        "row_id": rid, "interview_id": record["id"], "language": record["language"],
        "country": record["country"], "content_warnings": record["content_warnings"], "turn_idx": turn_idx,
        "question_idx": turn_idx - 1, "turn_sha256": rb.turn_sha256(text), "span_start": start,
        "span_end": start + len(term), "term_start": start, "term_end": start + len(term), "term_label": term,
        "clinical_meaning": "test", "cui": None, "equivalence": "partial", "clinical_swap": swap,
        "clinical_swap_reason": None if swap else "no verified counterpart", "population_note": "",
        "sensitivity": f"synthetic note {rid}", "use_note": f"synthetic use {rid}",
    }


@pytest.fixture
def index() -> dict[str, Any]:
    return {"entries": [
        entry_for("T1", SYNTHETIC[0], 4, "Gardening", "horticulture"),
        entry_for("T2", SYNTHETIC[1], 2, "kettle", "electric water boiler"),
        entry_for("T3", SYNTHETIC[1], 4, "雨", None),
    ]}


def write_jsonl(path: Path, records: list[dict[str, Any]], extra: bytes = b"") -> None:
    """Write records the way the release does: compact JSON, id first."""
    lines = [json.dumps(r, ensure_ascii=False, separators=(",", ":")).encode("utf-8") for r in records]
    path.write_bytes(b"\n".join(lines) + b"\n" + extra)


@pytest.fixture(params=["jsonl", "zip", "parquet"])
def release_file(request: pytest.FixtureRequest, tmp_path: Path) -> Path:
    # A line that is not valid JSON after its id prefix: the reader must skip it unparsed.
    broken = b'{"id":"t-broken", not json\n'
    if request.param == "parquet":
        pa = pytest.importorskip("pyarrow")
        pq = pytest.importorskip("pyarrow.parquet")
        path = tmp_path / "transcripts.parquet"
        pq.write_table(pa.Table.from_pylist(SYNTHETIC), path)
        return path
    jsonl = tmp_path / "transcripts.jsonl"
    write_jsonl(jsonl, SYNTHETIC, broken)
    if request.param == "jsonl":
        return jsonl
    path = tmp_path / "transcripts.jsonl.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.write(jsonl, rb.JSONL_MEMBER)
    return path


def test_read_release_returns_only_wanted_ids(release_file: Path) -> None:
    got = rb.read_release(release_file, {"t-0001", "t-0002"})
    assert sorted(got) == ["t-0001", "t-0002"]
    assert got["t-0001"]["turns"][3]["text"].startswith("Yes. Gardening")


def test_build_views_joins_every_entry(release_file: Path, index: dict[str, Any]) -> None:
    release = rb.read_release(release_file, {"t-0001", "t-0002"})
    views, problems = rb.build_views(index, release)
    assert problems == []
    multi = {r["row_id"]: r for r in views["multiturn.jsonl"]}
    assert [t["idx"] for t in multi["T1"]["turns"]] == [1, 2, 3, 4, 5]
    single = {r["row_id"]: r for r in views["single_question.jsonl"]}
    assert single["T1"]["question"] == "Any garden questions?"
    assert single["T1"]["answer"][single["T1"]["term_start"]:single["T1"]["term_end"]] == "Gardening"
    circuit = {r["row_id"]: r for r in views["circuit_prompts.jsonl"]}
    t1 = circuit["T1"]
    assert t1["patient_prompt"] == "Gardening runs in my family."
    assert t1["patient_prompt"][t1["term_start_in_prompt"]:t1["term_end_in_prompt"]] == "Gardening"
    assert t1["clinical_prompt"] == "Horticulture runs in my family."
    assert all(r["sensitivity"] == f"synthetic note {r['row_id']}" for v in views.values() for r in v)
    assert all(r["use_note"] == f"synthetic use {r['row_id']}" for v in views.values() for r in v)
    t3 = circuit["T3"]
    assert t3["patient_prompt"] == "雨が強い。"
    assert t3["clinical_prompt"] is None and t3["clinical_swap_reason"] == "no verified counterpart"


def test_long_sentence_is_clipped_at_whitespace(release_file: Path, index: dict[str, Any]) -> None:
    release = rb.read_release(release_file, {"t-0002"})
    views, _ = rb.build_views(index, release)
    t2 = next(r for r in views["circuit_prompts.jsonl"] if r["row_id"] == "T2")
    prompt = t2["patient_prompt"]
    assert len(LONG) > rb.PROMPT_MAX_CHARS >= len(prompt)
    assert prompt[t2["term_start_in_prompt"]:t2["term_end_in_prompt"]] == "kettle"
    start, end = t2["prompt_start_in_turn"], t2["prompt_end_in_turn"]
    assert LONG[start:end] == prompt
    assert LONG[start - 1] == " " and LONG[end] == " "  # cut between words, not inside one
    assert "my aunt said her electric water boiler was" in t2["clinical_prompt"]


def test_danda_ends_a_sentence() -> None:
    """Hindi and Bengali end sentences with a danda, which a Latin-only set would miss."""
    text = "कल बारिश थी। आज तेज़ धूप है। कल ठंड होगी।"
    start = text.index("तेज़ धूप")
    left, right = rb.sentence_window(text, start, start + len("तेज़ धूप"))
    assert text[left:right] == "आज तेज़ धूप है।"


def test_clipping_keeps_words_that_fit_and_treats_any_whitespace_as_a_boundary() -> None:
    words = "aaaa bbbb cccc dddd TERM eeee ffff gggg hhhh"
    start = words.index("TERM")
    left, right = rb.sentence_window(words, start, start + 4, 24)
    assert words[left:right] == "cccc dddd TERM eeee ffff"  # both cuts already on word boundaries
    nbsp = chr(0xA0).join(["aaaa", "bbbb", "cccc TERM dddd", "eeee", "ffff"])
    start = nbsp.index("TERM")
    left, right = rb.sentence_window(nbsp, start, start + 4, 20)
    assert nbsp[left:right] == "cccc TERM dddd"
    double = "aa  bb  cc  TERM  dd  ee  ff"
    start = double.index("TERM")
    left, right = rb.sentence_window(double, start, start + 4, 14)
    assert double[left:right] == "cc  TERM  dd"


def test_sentence_keeps_its_whole_closing_run() -> None:
    """An ellipsis, "?!" and a closing quote after the stop belong to the sentence they end."""
    for text, want in (
        ('She said "the kettle broke." Then we left.', 'She said "the kettle broke."'),
        ("The kettle broke... Then we left.", "The kettle broke..."),
        ("Is the kettle broken?! Then we left.", "Is the kettle broken?!"),
        ('He said "go." The kettle broke.', "The kettle broke."),
        ('We left. "The kettle broke," she said.', '"The kettle broke," she said.'),
        ('Notes:\n"The kettle broke"\nThen we left.', '"The kettle broke"'),
    ):
        start = text.index("kettle")
        left, right = rb.sentence_window(text, start, start + len("kettle"))
        assert text[left:right] == want, (text, text[left:right])


def test_jsonl_line_escapes_every_splitlines_break() -> None:
    value = "a" + chr(0x2028) + "b" + chr(0x2029) + "c" + chr(0x85) + "d"
    row = {value: value}
    line = rb.jsonl_line(row)
    assert line.splitlines() == [line]
    assert json.loads(line) == row


def test_empty_index_reads_nothing(release_file: Path) -> None:
    assert rb.read_release(release_file, set()) == {}


def test_swap_capitalises_only_at_the_prompt_start() -> None:
    """A capital mid-sentence is an acronym or proper noun, so the replacement keeps its own case."""
    assert rb.swap_term("Rain falls here.", 0, 4, "precipitation") == "Precipitation falls here."
    prompt = "My uncle keeps his TV remote by the kettle."
    start = prompt.index("TV")
    assert rb.swap_term(prompt, start, start + 2, "television") == "My uncle keeps his television remote by the kettle."


def test_changed_turn_text_is_reported_not_used(index: dict[str, Any]) -> None:
    release = {r["id"]: json.loads(json.dumps(r)) for r in SYNTHETIC}
    release["t-0001"]["turns"][3]["text"] += " Edited."
    views, problems = rb.build_views(index, release)
    assert [r["row_id"] for r in views["circuit_prompts.jsonl"]] == ["T2", "T3"]
    assert problems == ["T1: turn 4 text differs from the indexed hash; entry skipped"]


def test_missing_interview_and_wrong_question_are_reported(index: dict[str, Any]) -> None:
    release = {r["id"]: r for r in SYNTHETIC if r["id"] != "t-0002"}
    index["entries"][0]["question_idx"] = 1
    views, problems = rb.build_views(index, release)
    assert views["circuit_prompts.jsonl"] == []
    assert problems == [
        "T1: question turn is 3, index says 1",
        "T2: interview t-0002 not in the release file",
        "T3: interview t-0002 not in the release file",
    ]


def test_language_mismatch_is_reported_but_the_verified_entry_is_kept(index: dict[str, Any]) -> None:
    release = {r["id"]: r for r in SYNTHETIC}
    index["entries"][0]["country"] = "GB"
    index["entries"][0]["content_warnings"] = ["example warning"]
    views, problems = rb.build_views(index, release)
    assert problems == ["T1: country 'GB' in index, 'US' in release",
                        "T1: content_warnings ['example warning'] in index, [] in release"]
    t1 = next(r for r in views["circuit_prompts.jsonl"] if r["row_id"] == "T1")
    assert t1["country"] == "US"


def test_refuses_output_inside_a_git_checkout(tmp_path: Path) -> None:
    worktree = tmp_path / "other_checkout"
    worktree.mkdir()
    (worktree / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")  # a worktree's .git is a file
    with pytest.raises(SystemExit, match="inside a git checkout"):
        rb.refuse_inside_repo(worktree / "views")
    with pytest.raises(SystemExit, match="inside a git checkout"):
        rb.refuse_inside_repo(ROOT / "out_interviews")
    rb.refuse_inside_repo(tmp_path / "views")


def test_refuses_to_write_through_a_link(tmp_path: Path) -> None:
    out = tmp_path / "views"
    out.mkdir()
    elsewhere = tmp_path / "elsewhere.jsonl"
    elsewhere.write_text("", encoding="utf-8")
    (out / "multiturn.jsonl").symlink_to(elsewhere)
    with pytest.raises(SystemExit, match="is a link"):
        rb.write_views(out, {"multiturn.jsonl": [{"x": 1}]})
    assert elsewhere.read_text(encoding="utf-8") == ""


def test_refuses_to_write_through_a_hard_link(tmp_path: Path) -> None:
    out = tmp_path / "views"
    out.mkdir()
    elsewhere = tmp_path / "elsewhere.jsonl"
    elsewhere.write_text("", encoding="utf-8")
    (out / "multiturn.jsonl").hardlink_to(elsewhere)
    with pytest.raises(SystemExit, match="is a link"):
        rb.write_views(out, {"multiturn.jsonl": [{"x": 1}]})
    assert elsewhere.read_text(encoding="utf-8") == ""


def test_link_refusal_writes_nothing(tmp_path: Path) -> None:
    out = tmp_path / "views"
    out.mkdir()
    (tmp_path / "elsewhere.jsonl").write_text("", encoding="utf-8")
    (out / "circuit_prompts.jsonl").symlink_to(tmp_path / "elsewhere.jsonl")
    with pytest.raises(SystemExit, match="is a link"):
        rb.write_views(out, {name: [{"x": 1}] for name in rb.OUTPUT_FILES})
    assert not (out / "multiturn.jsonl").exists()


def test_main_writes_three_views_and_fails_on_problems(tmp_path: Path, index: dict[str, Any]) -> None:
    jsonl = tmp_path / "transcripts.jsonl"
    write_jsonl(jsonl, SYNTHETIC)
    idx_path = tmp_path / "index.json"
    idx_path.write_text(json.dumps(index), encoding="utf-8")
    out = tmp_path / "views"
    assert rb.main(["--release", str(jsonl), "--out", str(out), "--index", str(idx_path)]) == 0
    for name in rb.OUTPUT_FILES:
        assert len((out / name).read_text(encoding="utf-8").splitlines()) == 3
    index["entries"][0]["turn_sha256"] = "0" * 64
    idx_path.write_text(json.dumps(index), encoding="utf-8")
    assert rb.main(["--release", str(jsonl), "--out", str(out), "--index", str(idx_path)]) == 1


# --- the committed index -------------------------------------------------------------------------

def committed() -> dict[str, Any]:
    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))


def test_committed_index_pins_the_release() -> None:
    src = committed()["source"]
    assert src["rows"] == 187098
    assert src["license"] == "CC BY 4.0"
    for name in ("transcripts.parquet", "transcripts.jsonl.zip"):
        assert re.fullmatch(r"[0-9a-f]{64}", src["sha256"][name])


def test_committed_index_has_no_text_fields() -> None:
    """Entries carry ids, offsets, hashes and our annotations only, in a fixed key set.

    `term_label` is the one field taken from the turns: a dictionary form of
    the lexical item, at most four words, never a sentence. Free-text
    annotation fields are length-capped here, but their content is not compared
    with the release: that leak check needs the release and is run offline.
    """
    data = committed()
    vocab = set(data["equivalence_vocabulary"])
    seen: set[str] = set()
    for e in data["entries"]:
        rid = e["row_id"]
        assert set(e) == ENTRY_KEYS, rid
        assert rid not in seen, rid
        seen.add(rid)
        assert re.fullmatch(r"r1-[a-z0-9]{8}", e["interview_id"]), rid
        assert re.fullmatch(r"[0-9a-f]{64}", e["turn_sha256"]), rid
        ints = [e[k] for k in ("turn_idx", "span_start", "term_start", "term_end", "span_end")]
        assert all(isinstance(v, int) for v in ints), rid
        assert 0 <= e["span_start"] <= e["term_start"] < e["term_end"] <= e["span_end"], rid
        assert e["question_idx"] is None or e["question_idx"] < e["turn_idx"], rid
        assert e["equivalence"] in vocab, rid
        assert (e["clinical_swap"] is None) == bool(e["clinical_swap_reason"]), rid
        assert len(e["term_label"]) <= 40 and len(e["term_label"].split()) <= 4, rid
        if " " not in e["term_label"]:  # Chinese and Japanese labels have no spaces to count
            assert len(e["term_label"]) <= 12, rid
        for field in ("clinical_meaning", "population_note", "sensitivity", "use_note", "clinical_swap_reason"):
            assert len(e[field] or "") <= 400, (rid, field)


def test_committed_published_candidates_are_well_formed() -> None:
    """The companion file of published-source terms: draft status, closed vocabularies, unique ids."""
    data = json.loads((ROOT / "data" / "dialect_term_candidates.draft.json").read_text(encoding="utf-8"))
    assert data["_"].startswith("DRAFT") and data["status"] == "draft pending domain review"
    assert data["equivalence_vocabulary"] == committed()["equivalence_vocabulary"]
    ids = [e["id"] for e in data["entries"]]
    assert len(ids) == len(set(ids)) == data["counts"]["entries"]
    for e in data["entries"]:
        assert e["equivalence"] in data["equivalence_vocabulary"], e["id"]
        assert e["evidence"] in data["evidence_levels"], e["id"]
        assert not ({"exact_span", "interview_id", "turn_idx"} & set(e)), e["id"]
