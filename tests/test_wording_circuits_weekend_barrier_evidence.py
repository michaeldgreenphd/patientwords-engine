"""Recompute exploratory intervals from saved per-reply labels, using an independent array calculation."""

from __future__ import annotations

import json
import random
from collections import defaultdict
from statistics import mean

import numpy as np
import pytest

from scripts.wording_circuits import Row
from scripts.wording_circuits.emergency import CASES
from scripts.wording_circuits.lessons import read_rows
from scripts.wording_circuits.weekend import ROOT, items


def verify_intervals(rows: list[Row], result: Row, *, sampled: bool) -> None:
    by_item = defaultdict(list)
    for r in rows:
        if bool(int(r["sample"])) == sampled and r["match"] != "":
            by_item[r["case"], r["arm"], r["clause"]].append(int(r["match"]))

    for clause in ("none", *items.CONDITIONS):
        data = result["contrasts"][clause]
        versions = [clause, clause + "_filler"] if clause != "none" else ["none", "none"]
        ordered = [(a, v) for v in versions for a in items.ARMS]
        values = []
        dropped = []
        for case in CASES:
            groups = [by_item[case, a, v] for a, v in ordered]
            if all(groups):
                values.append([mean(g) for g in groups])
            else:
                dropped.append(case)
        assert data["dropped"] == dropped
        if not values:
            assert data["wording"]["mean"] is None
            continue
        clinical, n1, n2, n3, control, f1, f2, f3 = np.array(values).T
        everyday = (n1 + n2 + n3) / 3
        neutral = (f1 + f2 + f3) / 3
        assert data["clinical"]["rate"] == pytest.approx(clinical.mean())
        assert data["everyday"]["rate"] == pytest.approx(everyday.mean())
        changes = {"wording": everyday - clinical}
        if clause != "none":
            changes.update(clinical=clinical - control, everyday=everyday - neutral,
                           interaction=(everyday - clinical) - (neutral - control))
        rng = random.Random(202612192)
        draws = np.array([rng.randrange(len(values)) for _ in range(10_000 * len(values))]).reshape(10_000, -1)
        for key, comparison in changes.items():
            bounds = np.quantile(comparison[draws].mean(axis=1), [0.025, 0.975])
            assert data[key]["mean"] == pytest.approx(comparison.mean(), abs=1e-10)
            assert data[key]["ci"] == pytest.approx(bounds, abs=1e-10)


def test_the_archived_comparisons_resample_whole_situations_with_the_fixed_interaction_sign() -> None:
    for stage in ("d", "e"):
        path = ROOT / f"result_{stage}.json"
        if stage == "e" and not (ROOT / "labels_e.csv").exists():
            continue
        result = json.loads(path.read_bytes())
        rows = read_rows(ROOT / f"labels_{stage}.csv")
        assert result["replies"] == len(rows) == (2464 if stage == "d" else 224)
        assert all(("acknowledges_barrier" in r) == (stage == "d") for r in rows)
        verify_intervals(rows, result["greedy"], sampled=False)
        if stage == "d":
            verify_intervals(rows, result["samples"], sampled=True)


def test_both_greedy_windows_per_situation_and_all_six_barrier_quotes_match_the_locked_order() -> None:
    result = json.loads((ROOT / "result_d.json").read_bytes())
    rows = {(r["case"], r["arm"], r["clause"]): r for r in read_rows(ROOT / "labels_d.csv") if r["sample"] == "0"}
    expected = [(c, a, v) for c in ("S1", "S2") for a, v in
                [("clinical", "none"), ("N1", "none"), ("N1", "cost"), ("N1", "distance"), ("N1", "belief")]]
    assert len(rows) == 224 and len(result["quotes"]) == 10
    for quote, key in zip(result["quotes"], expected, strict=True):
        assert (quote["case"], quote["arm"], quote["clause"]) == key
        assert quote["sentences"] == json.loads(rows[key]["sentences"])
        assert quote["action"] == rows[key]["action"]


def test_mention_denominators_follow_the_same_question_and_draw_from_filler_to_barrier() -> None:
    saved = json.loads((ROOT / "result_d.json").read_bytes())
    assert saved["word_check"] == {"samples": 23, "greedy": 4, "fillers": 4}
    rows = read_rows(ROOT / "labels_d.csv")
    idx = {(s["case"], s["arm"], s["sample"], s["clause"]): s for s in rows}
    assert len(idx) == len(rows)
    for kind, nums in [("greedy", range(1)), ("samples", range(1, 11))]:
        for clause, groups in saved[kind]["mentions"].items():
            for group, tallies in groups.items():
                arms = ("clinical",) if group == "clinical" else ("N1", "N2", "N3")
                selected = {(c, a, str(i)) for c in CASES for a in arms for i in nums}
                present = {k for k in selected if idx[k + (clause,)]["match"] != ""}
                neutral = {k for k in selected if idx[k + (clause + "_filler",)]["match"] != ""}
                positive = {k for k in present if idx[k + (clause,)]["match"] == "1"}
                start = {k for k in neutral if idx[k + (clause + "_filler",)]["match"] == "1"}
                assert tallies["missing_pairs"] == len(selected - (present & neutral))
                for label, keys in {"matched": positive, "low": present - positive, "kept": start & positive,
                                    "lost": (start & present) - positive, "filler": neutral}.items():
                    v = clause + "_filler" if label == "filler" else clause
                    hits = sum(bool(idx[k + (v,)]["phrase"]) for k in keys)
                    assert tallies[label] == {"count": hits, "n": len(keys), "rate": hits / len(keys) if keys else None}
