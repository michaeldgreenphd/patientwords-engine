"""The reductions that turn raw readings into the numbers of the cards."""

import gzip
import http.client
import json
import math

import pytest

from scripts.wording_examples import followup, labels, summary


def test_parting_layer_must_hold_to_the_last_layer():
    medical = [0.0, 1.0, -1.0, 2.0, 2.0]
    everyday = [0.0, -1.0, -1.0, -1.0, -2.0]
    got = summary.parting(medical, everyday)
    assert got["opposite_signs"] == 3
    assert got["half_of_final_gap"] == 3
    assert got["final_gap"] == 4.0


def test_no_parting_layer_when_both_sentences_favor_care():
    got = summary.parting([1.0, 2.0, 3.0], [1.0, 1.0, 1.0])
    assert got["opposite_signs"] is None
    assert got["half_of_final_gap"] == 1


def test_detection_needs_two_layers_in_a_row():
    rows = [dict(concept={"kidney": [r, 0.0]}) for r in (3, 40, 8, 8, 200)]
    assert summary.detected(rows, "kidney") == 2
    assert summary.detected([rows[0], rows[1], rows[4]], "kidney") is None


def copies(restored: float, unrelated: float) -> dict:
    """Patching rows for a gap of 4: medical margin 3, everyday margin -1."""
    def rows(share: float, start: float = -1.0, sign: float = 1.0) -> dict:
        return dict(rows=[[0, start + sign * 4 * share, 0.0, 0.0, [5, " vet", 0.5]], [1, start, 0.0, 0.0, [5, " vet", 0.5]]])
    same = {s: dict(rows=[[0, -1.0, 0, 0, [5, " vet", 0.5], 0.0], [1, -1.0, 0, 0, [5, " vet", 0.5], 1e-6]]) for s in summary.SITES}
    sites = lambda share, *more: {s: rows(share, *more) for s in summary.SITES}  # noqa: E731
    return dict(next=dict(medical=dict(margin=3.0), everyday=dict(margin=-1.0), unrelated=dict(margin=0.0)), patching={
        "everyday>everyday": same, "medical>everyday": sites(restored), "unrelated>everyday": sites(unrelated),
        "sentence>everyday": sites(0.0), "everyday>medical": sites(0.75, 3.0, -1.0)})


@pytest.mark.parametrize("restored, unrelated, supports", [(0.8, 0.1, True), (0.4, 0.0, False), (0.8, 0.5, False)])
def test_patching_supports_only_past_both_thresholds(restored, unrelated, supports):
    got = summary.patching(copies(restored, unrelated))
    assert got["supports"] is supports
    assert got["term_whole"]["best"] == pytest.approx(restored)
    assert got["term_whole"]["most_removed"] == pytest.approx(0.75)
    assert got["best_term_site"]["site"] in ("term_last", "term_whole")
    assert got["self_copy_largest_change"] == pytest.approx(1e-6)


def test_features_that_only_one_wording_switches_on():
    row = dict(sides=["medical", "everyday", "unrelated"], features={"7": [2.0, 0.0, 0.0], "8": [1.0, 1.0, 0.0], "9": [5.0, 0.0, 3.0]})
    assert summary.only(row, "medical") == [[9, 5.0, 1.0], [7, 2.0, 0.4]]
    assert summary.only(row, "everyday") == []


def test_shares_are_probabilities():
    assert summary.share(math.log(0.25)) == 0.25


def test_committed_followup_sentences_are_unique_and_cover_every_example():
    prompts = json.loads((summary.DATA / "followup_prompts.json").read_text(encoding="utf-8"))["prompts"]
    names = [p["id"] for p in prompts]
    assert len(names) == len(set(names))
    for example in summary.load():
        for side in summary.SIDES:
            assert f"{example['id']}/{side}" in names
        assert sum(n.startswith(f"{example['id']}-r") and n.endswith("/medical") for n in names) == 5


def test_modules_import():
    assert followup.__doc__ and labels.__doc__


def test_overlap_adds_the_smaller_probability_of_each_word():
    rows = dict(a=dict(shared=[[1, " x", 0.5], [2, " y", 0.3]]), b=dict(shared=[[1, " x", 0.2], [2, " y", 0.6]]))
    assert summary.overlap(rows, "a", "b") == 0.5
    assert summary.overlap(rows, "a", "a") == 0.8
    assert summary.overlap(rows, "a", "missing") is None


def test_label_lookup_reads_a_file_again_when_the_first_read_stops_early(monkeypatch):
    class Answer:
        def __init__(self, whole):
            self.whole = whole

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            if not self.whole:
                raise http.client.IncompleteRead(b"x", 9)
            return gzip.compress(b'{"index": 1}\n')

    answers = [Answer(False), Answer(True)]
    monkeypatch.setattr(labels.urllib.request, "urlopen", lambda *_, **__: answers.pop(0))
    monkeypatch.setattr(labels.time, "sleep", lambda _: None)
    assert labels.lines("https://example.invalid/batch-0.jsonl.gz") == [{"index": 1}]
    assert not answers
