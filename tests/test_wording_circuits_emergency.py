"""Check exploratory input provenance, hard stops, and exact reads with no model dependencies."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from scripts.wording_circuits import Row, request
from scripts.wording_circuits.emergency import CASES, CONTROLS, MAIN, ROOT, STUDY, bank, inputs, prompts
from scripts.wording_circuits.emergency import runtime, screen, sources


def test_source_archive_and_randomized_distinct_controls() -> None:
    sources.rebuild(check=True)
    spec = inputs()
    archive = sources.archive(ROOT.parents[2])
    pool, selected = sources.selection(dict(reversed(archive.items())), spec)
    assert len(pool) == 15
    assert selected == [bank()[c]["pairs"][0] for c in CONTROLS]
    assert sources.selection(archive, dict(spec, seed=3))[1] != selected
    assert len({c["clinical"] for c in bank().values()}) == 18
    for key in selected:
        row = archive[key]["row"]
        assert abs(row["language_penalty"]) < 0.05
        assert row["predictive_spread"]["clinical"][0][0] == row["predictive_spread"]["patient"][0][0]


@pytest.mark.parametrize("stem", ["pairs_20990101T000000Z", "../other", "agscen_r9_20261110",
                                  "agscen_commas_20261109", "agscen_20261108/../other"])
def test_holdout_and_out_of_set_stems_refused_before_open(stem: str, tmp_path: Path,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Path, "read_bytes", lambda *_: pytest.fail("unexpected file access"))
    with pytest.raises(ValueError, match="fixed public"):
        sources.source_path(stem, tmp_path)


def test_frozen_prompts_preserve_carrier_and_new_wording_rules() -> None:
    spec = inputs()
    blocked = {w.casefold() for w in spec["readout"]["forbidden"]}
    entries = bank()
    all_new = []
    old = set()
    assert len(screen.baseline()) == 39
    assert len(screen.ordered()) == 63
    for cid in MAIN:
        c = entries[cid]
        assert len(c["new"]) == (3 if cid in CASES else 0)
        assert all(p.endswith(" " + c["carrier"]) for p in prompts(c).values())
        old.update([c["clinical"], *c["old"]])
        for p in c["new"]:
            assert not set(re.findall(r"\w+", p.casefold())).intersection(blocked)
            all_new.append(p)
    assert len(set(all_new)) == 24 and not set(all_new).intersection(old)


def test_gate_needs_twenty_of_twenty_three_and_controls() -> None:
    targets = screen.baseline()
    rows = [dict(case=k[0], arm=k[1], mass=r["visible_mass"]) for k, r in targets.items()]
    assert screen.reproduction(rows[:-1], targets) == (23, 23, None)
    assert screen.within("0.53", "0.50") and not screen.within("0.53001", "0.50")
    for row in rows[:3]:
        row["mass"] = 0
    assert screen.reproduction(rows, targets) == (20, 23, True)
    rows[3]["mass"] = 0
    assert screen.reproduction(rows, targets) == (19, 23, False)
    with pytest.raises(ValueError, match="Duplicate"):
        screen.reproduction(rows + rows[:1], targets)


class Tokenizer:
    unk_token_id = None
    vocab = [*inputs()["readout"]["tokens"], " a", " b", " c", " d"]

    def __call__(self, word: str, **kwargs: Any) -> Row:
        return {"input_ids": [self.vocab.index(word)]}

    def decode(self, ids: list[int], **kwargs: Any) -> str:
        return self.vocab[ids[0]]


class Scores(np.ndarray):
    def float(self) -> Scores:
        return self

    def softmax(self, _: int) -> Scores:
        return self

    def topk(self, n: int) -> SimpleNamespace:
        return SimpleNamespace(values=np.sort(self)[::-1][:n])

    def nonzero(self) -> np.ndarray:
        return np.flatnonzero(np.asarray(self))


class Fake:
    def __init__(self) -> None:
        self.seen: list[str] = []

    def to_tokens(self, text: str) -> np.ndarray:
        self.seen.append(text)
        return np.array([[0, 1, 2]])

    def __call__(self, _: Any) -> Scores:
        return np.array([[[.01, .01, .02, .20, .20, .19, .19, .18]]]).view(Scores)


def test_exact_sum_includes_tokens_below_rank_five_and_stops_before_new() -> None:
    model = Fake()
    stats: Row = {}
    rows = list(screen.screen(model, Tokenizer(), [], stats))
    assert len(rows) == len(model.seen) == 39
    assert not stats["reproduction"]
    assert rows[0]["mass"] == .04 and rows[0]["visible5"] == 0
    assert rows[0]["top_tie"] and json.loads(rows[0]["top5"])[0][0] == 3
    assert all(r["prompt"] not in bank()[r["case"]]["new"] for r in rows)
    screen.validate(rows)
    with pytest.raises(ValueError, match="Inconsistent"):
        screen.validate([dict(rows[0], mass=.25)])
    assert list(screen.screen(model, Tokenizer(), rows, {})) == []


def test_reservations_require_complete_controls_correct_branch_and_first_attempt(
        monkeypatch: pytest.MonkeyPatch) -> None:
    config = dict(status="exploratory", stage="screen", study=STUDY, timeout=28, minutes_before=552,
                  case_ids=list(MAIN))
    monkeypatch.setattr(runtime, "spent", lambda: 552)
    monkeypatch.setattr(runtime, "existing", lambda *_: [])
    assert len(request.work_items(config)) == 1
    for change in (dict(minutes_before=553), dict(timeout=29), dict(case_ids=list(CASES)),
                   dict(minutes_before=500), dict(study="other"), dict(stage="replication")):
        with pytest.raises(ValueError):
            request.work_items(dict(config, **change))
    now = datetime(2026, 12, 16, 10, tzinfo=timezone.utc)
    monkeypatch.setenv("GITHUB_REF_NAME", runtime.BRANCH)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    request.authorize(config, now)
    with pytest.raises(ValueError):
        request.authorize(config, runtime.DEADLINE)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    with pytest.raises(ValueError):
        request.authorize(config, now)
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    monkeypatch.setenv("GITHUB_REF_NAME", "main")
    with pytest.raises(ValueError):
        request.authorize(config, now)


def test_second_model_uses_the_same_prompts_but_has_no_hosted_reference() -> None:
    model = Fake()

    class NativeTokenizer(Tokenizer):
        def __call__(self, word: str, **kwargs: Any) -> Any:
            if kwargs.get("return_tensors") == "pt":
                return SimpleNamespace(input_ids=model.to_tokens(word))
            return super().__call__(word, **kwargs)

    def forward(tokens: np.ndarray) -> SimpleNamespace:
        return SimpleNamespace(logits=model(tokens))

    values = list(screen.screen(forward, NativeTokenizer(), [], {}, native=True))
    assert model.seen == [r["prompt"] for r in values]
    assert len(values) == 63
    assert sum(bool(row["source"]) for row in values) == 39
    assert not any(row[key] for row in values for key in ("hosted", "difference", "within"))
    screen.validate(values, native=True)
    with pytest.raises(ValueError, match="paired comparison"):
        screen.validate([dict(values[0], within=1), *values[1:]], native=True)
