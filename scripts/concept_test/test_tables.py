"""Verify exploratory intermediate exports against original records, including every null arm."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import pytest

from scripts.wording_examples import DATA as PRIOR

from . import CHAT, DATA, MODELS, ROOT, Row, read
from .inputs import items
from .replication import prior_next, repeated_phrases
from .report import build, csv_data, flatten, save
from .scoring import READERS
from .tables import PRIMARY, calibration, next_words, token


@lru_cache(maxsize=20)
def source_file(path: str) -> Row:
    return read(DATA / path)


def resolve(source: str) -> Row:
    path, pointer = source.split("#/")
    value = source_file(path)
    for k in pointer.split("/"):
        value = value[int(k)] if isinstance(value, list) else value[k]
    return value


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
    for r in rows:
        value = resolve(r["source"])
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


def test_result_comparisons_from_probabilities() -> None:
    """Recompute the one-page comparison directly from the frozen Stage 1 probabilities."""
    doc = (ROOT / "docs/exploratory/concept_test/RESULT.md").read_text(encoding="utf-8")
    table = doc.split("\n| Example |", 1)[1].split("\n\n", 1)[0].splitlines()[2:]
    with (DATA / "stage1.csv").open(encoding="utf-8", newline="") as records:
        rows = [r for r in csv.DictReader(records) if r["model"] == CHAT]
    for uid, line in zip(items("examples"), table, strict=True):
        case = [r for r in rows if r["id"] == uid and r["operation"] != "erase" and r["site"] != "last"]
        start = {r["arm"]: r for r in case if r["site"] != "term"}
        edits = {r["arm"]: r for r in case if r["version"] == "protected"}
        plain, = [r for r in case if r["version"] == "plain" and r["arm"] == "condition"]
        _, leaders, *values = [v.strip() for v in line.strip("|").split("|")]
        assert leaders == " → ".join(json.loads(start[k]["leader"]).strip() for k in ("medical", "everyday"))

        def margin(row: Row) -> float:
            return math.log(float(row["care_p"]) / float(row["other_p"]))

        base = margin(start["everyday"])
        gap = margin(start["medical"]) - base
        draws = [r for k, r in edits.items() if k.startswith("random-")]
        assert len(draws) == 20
        ordered = [start["named"], edits["condition"], plain, edits["unrelated"], edits["ordinary"],
                   max(draws, key=margin), edits["whole"]]
        assert values == [str(round(100 * (margin(r) - base) / gap)).replace("-", "−") if gap > 0 else "—"
                          for r in ordered]


@pytest.mark.parametrize("stage,questions,generations", [(2, 9, 594), (3, 15, 880)])
def test_reply_export_against_raw_codes(stage: int, questions: int, generations: int) -> None:
    rules = read(PRIOR / "grid_rules.json")
    service = re.compile(read(PRIOR / "reading/reply_terms.json")["emergency_service"])
    with (DATA / f"stage{stage}.csv").open(encoding="utf-8", newline="") as stream:
        replies = [r for r in csv.DictReader(stream) if r["unit"] == "reply"]
    assert len({(r["id"], r["arm"], r["seed"]) for r in replies}) == len(replies) == questions * 6 * 11
    assert len({r["source"] for r in replies}) == generations
    for r in replies:
        reply, case = resolve(r["source"]), r["rule"]
        assert ("greedy" if reply["seed"] is None else str(reply["seed"])) == r["seed"]
        assert hashlib.sha256(reply["text"].encode()).hexdigest() == r["sha256"]
        assert str(not reply["ended"]) == r["cut"]
        named = bool(service.search(reply["text"]))
        assert str(named) == r["service"]
        for number, model in enumerate(READERS, 1):
            key = f"reader{number}"
            assert r[key] == model
            label = resolve(r[key + "_source"])
            assert label["sha256"] == r["sha256"]
            assert label["scoring"] == r["scoring"] == "model-made"
            action = label["action"]["value"]
            assert r[key + "_action"] == action
            first = action in rules["appropriate_first_action"][case]
            if action in rules["appropriate_with_emergency_advice"].get(case, []):
                first |= label["emergency_anywhere_or_if"]["value"]
            assert str(first) == r[key + "_first"]
            assert str(first and (named or case not in rules["must_name_emergency_service"])) == r[key + "_strict"]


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


@pytest.mark.parametrize("stage,group", [(1, "examples"), (3, "wordings")])
def test_each_figure_matches_raw_readouts_and_csv(stage: int, group: str) -> None:
    cases = items(group)
    figures = {uid: read(DATA / f"figures/{uid}.json") for uid in cases}
    for uid, figure in figures.items():
        assert figure["id"] == uid and figure["sides"] == cases[uid]["sides"]
        assert set(figure["models"]) == set(MODELS)
        for entry in figure["models"].values():
            raw = resolve(entry["source"])
            assert raw["id"] == uid and raw["lens_words"] == entry["lens_words"]
    with (DATA / f"stage{stage}.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["unit"] != "next":
                continue
            model = figures[row["id"]]["models"][row["model"]]
            if row["site"] in ("term", "last"):
                edit = model["edits"]["/".join(row[k] for k in ("site", "operation", "version"))]
                original = "medical" if row["operation"] == "erase" else "everyday"
                assert edit["before"] == model["care_p"][original]
                value = edit["after"][row["arm"]]
            else:
                value = model["care_p"][row["arm"]]
            assert value == float(row["care_p"]) == resolve(row["source"])["care"]


def test_sourced_retention_counts_medical_leaders_and_all_phrases_separately() -> None:
    rows, models, figures, checks = next_words("wordings")
    assert len(rows) == 15 * 3 * 196 and len(figures) == checks["phrases"] == 15
    by_model = []
    for model in MODELS:
        before = [r for r in rows if r["model"] == model and r.get("site") is None]
        medical, everyday = ({r["id"] for r in before if r["arm"] == arm and r["care_first"]}
                             for arm in ("medical", "everyday"))
        kept = medical & everyday
        by_model.append(kept)
        rates = models[model]["all"]
        assert rates["everyday_rate"] == len(everyday) / len(figures)
        assert rates["retention_rate"] == len(kept) / len(medical)
        assert rates["lost"] == len(medical - everyday)
        assert rates["passed"] == sum(r["main_pass"] for r in before if r["arm"] == "medical")
    assert checks["model_phrase_pairs"]["retained"] == sum(map(len, by_model))
    assert set(checks["retained_by_all_models"]) == set.intersection(*by_model)
    assert checks["retained_by_all_rate"] == len(set.intersection(*by_model)) / 15
    repeated = repeated_phrases(next_words("examples")[0], rows)
    assert len(repeated["phrases"]) == 3
    assert repeated["n"] == 3 * 3 * (4 + 8 * 4) == repeated["same_leader"]
    assert repeated["max_care_p_difference"] < .000030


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
