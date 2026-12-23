"""Verify exploratory intermediate exports against original records, including every null arm."""

from __future__ import annotations

import csv
import io
import json
import math
from collections import defaultdict
from pathlib import Path

import pytest

from . import DATA, MODELS, Row, read
from .inputs import items
from .replication import prior_next
from .report import build, csv_data, flatten, save
from .scoring import READERS
from .tables import PRIMARY, calibration, next_words, token


def test_all_prompts_and_strengths() -> None:
    rows, locked = calibration()
    assert len(rows) == 3 * 9 * 12
    for model in MODELS:
        selected = [r for r in rows if r["model"] == model and r["chosen"]]
        assert len(selected) == 12
        for name in ("swap", "random"):
            assert sum(r[name + "_hit"] for r in selected) == locked["models"][model]["chosen"][name]


def test_verify_next_word_numbers_independently() -> None:
    result = build(1)
    rows = list(csv.DictReader(io.StringIO(result["stage1.csv"].decode())))
    assert len(rows) == 9 * 3 * (4 + 2 * 2 * 2 * 24)
    data: dict[tuple[str, str], dict[str, Row]] = defaultdict(dict)
    files = {}
    for r in rows:
        path, pointer = r["source"].split("#/")
        if path not in files:
            files[path] = read(DATA / path)
        value = files[path]
        for k in pointer.split("/"):
            value = value[int(k)] if isinstance(value, list) else value[k]
        assert json.loads(r["leader"]) == value["first"]["word"]
        assert math.isclose(float(r["log_odds"]), math.log(float(r["care_p"]) / float(r["other_p"])),
                            abs_tol=1e-9)
        if not r["site"] or "/".join([r["site"], r["operation"], r["version"]]) == PRIMARY:
            data[r["model"], r["id"]][("edit-" if r["site"] else "") + r["arm"]] = r
    for points in data.values():
        assert len(points) == 3 + 24
        start = float(points["everyday"]["log_odds"])
        gap = float(points["medical"]["log_odds"]) - start
        edit = points["edit-condition"]
        shift = float(edit["log_odds"]) - start
        others = [float(v["log_odds"]) - start for k, v in points.items()
                  if k.startswith("edit-random") or k == "edit-unrelated"]
        assert len(others) == 21
        passed = (gap > 0 and shift / gap >= .5 and all((shift - v) / gap >= .25 for v in others)
                  and edit["care_first"] == "True")
        assert str(passed) == edit["main_pass"]


def test_figure_and_historical_readouts() -> None:
    rows, models, figures, checks = next_words("examples")
    assert checks["six_by_three"]["n"] == 18
    assert checks["six_by_three"]["lost"] == sum(v["groups"]["wording_changes"]["lost"]
                                                for v in models.values())
    assert checks["max_overlap"] <= 1e-7 and checks["max_null_error"] <= 1e-7
    assert list(figures) == list(items("examples"))
    for uid, figure in figures.items():
        for m, data in figure["models"].items():
            assert len(data["edits"]) == 8
            assert all(len(v["after"]) == 24 for v in data["edits"].values())
            for name, panel in data["edits"].items():
                side = "everyday" if "write" in name else "medical"
                assert panel["before"] == data["care_p"][side]
            assert models[m]["cases"][uid]["figure"] == f"figures/{uid}.json"
    prior = prior_next(figures, rows)
    assert all(v["same_leader"] == v["n"] == 27 for v in prior["leaders"].values())
    assert prior["base_lens"]["same_ranked_eight"] == prior["base_lens"]["n"] == 702


def test_csv_roundtrip_and_stale_detection(tmp_path: Path) -> None:
    trial = '=1,\n"\t '
    reply = dict(seed=None, readers={m: dict(first=True, strict=False) for m in READERS})
    body = csv_data([{"arm": "medical", "leader": token(trial)}, *flatten([reply])])
    first, second = list(csv.DictReader(io.StringIO(body.decode())))
    assert json.loads(first["leader"]) == trial and first["seed"] == ""
    assert second["reader1_first"] == "True" and second["reader2_strict"] == "False"
    assert second["seed"] == "greedy" and second["leader"] == ""
    outputs = {"check.csv": body}
    save(outputs, tmp_path, check=False)
    save(outputs, tmp_path, check=True)
    (tmp_path / "check.csv").write_bytes(b"incorrect")
    with pytest.raises(ValueError, match="stale"):
        save(outputs, tmp_path, check=True)
