"""Offline boundary tests for exploratory screening, recovery, controls and selection."""

from __future__ import annotations

import json
from pathlib import Path
from xml.etree import ElementTree

import pytest

from scripts.wording_circuits import CONTROL, COUNT, Case, Row, cases
from scripts.wording_circuits.figure import figure, scale, ticks
from scripts.wording_circuits.readout import Readout
from scripts.wording_circuits.records import check_ratio
from scripts.wording_circuits.report import common_winners, render, repeated_gaps
from scripts.wording_circuits.rules import (choose_heads, draws, flagged, knockout_passes, layer_results,
                                           promoted, recovery, screen, supported)


def toy(gap: float, edit: float = 0.1, metric: str = "mass", cid: str = "X") -> list[Row]:
    return [dict(case=cid, frame=i, gap=gap, neutral_gap=edit, metric=metric) for i in range(1, COUNT + 1)]


def test_gap_floor_keeps_reverse_effects_and_overshoots() -> None:
    assert recovery(0.04999, 0.03) is None
    assert recovery(-0.01, 1) is None
    assert recovery(0, 0) is None
    assert recovery(-0.05, -0.025) == 0.5
    assert recovery(0.2, -0.05) == -0.25
    assert recovery(-0.25, -0.5) == 2
    with pytest.raises(ValueError):
        recovery(float("nan"), 0)
    check_ratio(dict(gap="0.02", remaining="0.02", recovery=""), "remaining", "recovery")
    with pytest.raises(ValueError):
        check_ratio(dict(gap="0.2", remaining="0.1", recovery="0.9"), "remaining", "recovery")


def test_named_starts_need_nine_votes_in_one_direction_on_the_same_frames() -> None:
    rows = toy(-0.15)
    for row in rows[-3:]:
        row["gap"] = 0.2
    assert screen(rows).passes and screen(rows).direction == "changed"
    assert screen(rows).votes == 9
    rows[0]["neutral_gap"] = -0.15
    assert not screen(rows).passes and screen(rows).votes == 8
    assert not screen(toy(0.14999)).passes
    assert not screen(toy(0.9)[:-1]).passes
    assert not screen(toy(0.15, 0.15)).passes
    assert not screen(toy(0.16, -0.17)).passes


def test_distribution_screen_requires_strict_neutral_gain_and_twice_the_edit() -> None:
    assert screen(toy(0.2, 0.1, "KL")).passes
    assert not screen(toy(0.19999, 0.1, "KL")).passes
    assert not screen(toy(0, 0, "KL")).passes
    assert screen(toy(0.01, 0, "KL")).passes


def test_ranking_caps_the_largest_medians_without_promoting_screen_only_or_control() -> None:
    bank: dict[str, Case] = {str(i): {"role": "screen"} for i in range(9)}
    bank.update({CONTROL: {"role": "negative control"}, "extra": {"role": "screen only"}})
    rows = [r for i, cid in enumerate(bank) for r in toy(-0.2 - i / 20, cid=cid)]
    assert promoted(rows, bank) == list("876543")


def cells() -> list[Row]:
    return [dict(frame=i, layer="3", site="term", recovery=0.5 if i <= 9 else "",
                 control=0.099 if i <= 9 else "", filler_effect=0.02 if i <= 9 else "")
            for i in range(1, 13)]


def test_layer_requires_replication_in_one_site_with_small_absolute_control_and_filler() -> None:
    rows = cells()
    assert flagged(rows, False) == [3]
    assert layer_results(rows, False)[0]["dropped"] == 3
    rows[0]["filler_effect"] = 0.1
    assert not flagged(rows, True)
    assert flagged(rows, False) == [3]
    rows[0]["control"] = -1.0
    assert not flagged(rows, False)
    split = [dict(row, site="term" if i < 6 else "final") for i, row in enumerate(cells())]
    assert not flagged(split, False)
    all_layers = [dict(r, layer=i) for i in range(10) for r in cells()]
    assert flagged(all_layers, False) == list(range(6))


def test_head_limit_and_random_draws_are_reproducible_disjoint_and_layer_matched() -> None:
    values = {(layer, head): [0.8 - 0.1 * head] * 12 for layer in (1, 2, 3) for head in range(8)}
    chosen = choose_heads(values, 8)
    assert len(chosen) == 8 and len({h[0] for h in chosen}) == 3
    assert not choose_heads({(0, 0): [0.8] * 8, (0, 1): [-0.1] * 12}, 8)
    samples = draws(chosen, 8)
    assert samples == draws(chosen, 8) and len(samples) == 20
    for sample in samples:
        assert len(sample) == len(set(sample)) == len(chosen)
        assert not set(sample).intersection(chosen)
        assert sorted(layer for layer, _ in sample) == sorted(layer for layer, _ in chosen)


def test_every_random_draw_must_pass_and_the_negative_control_can_veto_a_claim() -> None:
    rows = [dict(frame=i, draw=str(d), source="X", exploratory_test="knockout", recovery=0.5 if d == 0 else 0.05)
            for i in range(1, 13) for d in range(21)]
    assert knockout_passes(rows)
    assert not knockout_passes(rows[:-1])
    assert not supported(rows)
    assert not supported(rows + [dict(r, source=CONTROL) for r in rows])
    assert supported(rows + [dict(r, source=CONTROL, recovery="") for r in rows])
    for row in rows:
        if row["draw"] == "20" and row["frame"] <= 4:
            row["recovery"] = -0.1
    assert not knockout_passes(rows)


def test_prefix_readout_counts_longer_pieces_but_never_shorter_or_other_case() -> None:
    class Tokenizer:
        def get_vocab(self) -> dict[str, int]:
            return {"▁ab": 1, "▁abc": 2, "▁a": 3, "▁Ab": 4, "ab": 5, "▁zz": 6}

    model = type("Fake", (), {"tokenizer": Tokenizer()})
    read = Readout(model, {"answer_starts": [" ab", " zz"], "primary_count": 1})
    assert read.selected == [1, 2]
    assert read.exact == {" ab": 1, " zz": 6}
    partial = Readout(model, {"answer_starts": [" ab", " unmapped"], "primary_count": 2})
    assert partial.ids[" unmapped"] == [] and partial.selected == [1, 2]
    with pytest.raises(ValueError, match="No primary"):
        Readout(model, {"answer_starts": [" unmapped"], "primary_count": 1})


def test_figures_are_parseable_with_missing_and_extreme_values() -> None:
    rows = cells()
    for row in rows:
        row["recovery"] = ""
        row["control"] = ""
    plot = figure(CONTROL, layer_results(rows, False))
    ElementTree.fromstring(plot)
    assert "No ratios" in plot and "exploratory" in plot
    rows += [dict(r, layer=4, site="final", recovery=-1.25, control=1.2) for r in cells()]
    svg = figure(CONTROL, layer_results(rows, False))
    ElementTree.fromstring(svg)
    assert "-125%" in svg and "Unrelated" in svg and "Patch" in svg


def test_the_plot_preserves_the_linear_center_and_shows_extreme_control_values() -> None:
    assert all(scale(x) == x for x in (-1, -0.5, 0, 0.5, 1))
    assert ticks([-69.3, 0.42, 1]) == [-100, -10, -1, -0.5, 0, 0.5, 1]
    assert scale(-100) < scale(-69) < scale(-10) < scale(-1)
    assert scale(-1) - scale(-10) == pytest.approx(scale(-10) - scale(-100))
    assert scale(10) == -scale(-10)
    assert ticks([0, 4])[-1] == 10


def test_the_gap_comparison_uses_one_baseline_per_frame_and_detects_floor_crossings() -> None:
    first = [dict(case="X", frame=1, gap=0.04), dict(case="X", frame=2, gap=0.25)]
    layer = [dict(frame=1, gap=0.05, metric="KL"), dict(frame=2, gap=0.30, metric="KL")]
    table = repeated_gaps(first, {"X": [*layer, layer[0]]})
    assert table[-1] == "| X | nats | 0.145 | 0.175 | 0.050 | 1 |"
    with pytest.raises(ValueError, match="layer baseline"):
        repeated_gaps(first, {"X": [*layer, dict(layer[0], gap=0.06)]})


def test_report_shows_a_partial_screen_and_both_neutral_comparisons() -> None:
    first, second = json.dumps([[2, " x", 0.4]]), json.dumps([[1, " y", 0.2]])
    rows = [dict(row, kl=0.4, neutral_kl=0.2, flip=1, neutral_flip=0,
                 top_ref=first, top_changed=second, top_neutral=first) for row in toy(0.4, 0.2, "KL", CONTROL)[:8]]
    coverage = dict(case_ids=[CONTROL], partial=True, note="The run ended early.")
    report, plots = render("stage1", rows, coverage, cases(), "abc")
    assert not plots and "partial" in report and "8 case and rewording pairs" in report
    assert "Edit gap" in report and "Edit changes" in report and "control" in report
    assert '| <code>" x"</code> (8) | <code>" y"</code> (8) | <code>" x"</code> (8) |' in report
    assert "The control also passed" not in report
    extra = [dict(rows[0], frame=i) for i in range(9, 13)]
    full, _ = render("stage1", rows + extra, dict(coverage, partial=False), cases(), "abc")
    assert "The control also passed" in full and "No eligible case passed" in full


def test_top_choice_summary_breaks_ties_by_identifier_and_keeps_table_cells_safe() -> None:
    rows = [dict(top_ref=json.dumps([[i, x, 1.0]])) for i, x in
            ((5, "c"), (2, " <a>|"), (3, "b"), (2, " <a>|"), (3, "b"))]
    assert common_winners(rows, "ref") == '<code>" &lt;a&gt;&#124;"</code> (2), <code>"b"</code> (2)'


def test_report_check_detects_edits_even_if_table_numbers_are_unchanged(tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.wording_circuits import report
    from scripts.wording_circuits.records import write_csv

    folder = tmp_path / "docs/exploratory"
    folder.mkdir(parents=True)
    source = tmp_path / "stage1.csv"
    write_csv(source, "stage1", [])
    dest = folder / "stage1.md"
    (folder.parent / "README.md").write_text(dest.name, encoding="utf-8")
    state = tmp_path / "coverage.json"
    state.write_text(json.dumps({"stage1": dict(case_ids=[], note="The screen did not run.")}), encoding="utf-8")
    monkeypatch.setattr(report, "DATA", tmp_path)
    monkeypatch.setattr(report, "DOCS", folder)
    monkeypatch.setattr(report, "COVERAGE", state)
    monkeypatch.setattr(report, "report_path", lambda stage: folder / f"{stage}.md")
    original = report.read_csv
    monkeypatch.setattr(report, "read_csv", lambda stage: original(stage, tmp_path))
    report.sync(check=False)
    report.sync()
    dest.write_text("exploratory\n", encoding="utf-8")
    with pytest.raises(ValueError, match="differs"):
        report.sync()


def test_committed_exploratory_reports_and_figures_match_the_csvs() -> None:
    from scripts.wording_circuits.report import sync

    sync(check=True)
