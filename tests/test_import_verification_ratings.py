"""Physician verification ratings import (scripts/import_verification_ratings.py) - offline.

Pins Krippendorff's alpha against the worked examples of Krippendorff (2011), "Computing Krippendorff's
Alpha-Reliability" (binary 0.095, two-coder nominal 0.692, four-coder nominal with missing data 0.743, the same data
ordinal 0.815, the coincidence matrix and the ordinal difference table); the item-level bootstrap against a
direct reference (a script's versions resampled together) and no interval from one item; every named refusal (an
export inside the repository, bundle and questions sha256, unknown ids, bad values and wrongly typed fields, identity
fields and addresses, malformed events, events on another bundle even with the rater excluded, broken reveal rules,
outputs that exist); first against latest answers, with any later change counted; blind answers of reveal items
taken from the reveal event, with later changes counted and a post-reveal sensitivity analysis; complete ratings
only; exclusion of named raters and the warning for a removed one; the combined tier rule (odd, even, even split to
the more urgent, fewer than two answers, abstentions) and the proposed adjudication file, which advice_eval.py
analyze scores as not claim grade; determinism under a seed; and an integration test over a synthetic export the verification app's own server code
wrote over the real task bundle (tests/fixtures/verification_export_synthetic.json), checked against an oracle the
generating script computed from what it saved, with alpha values from the third-party `krippendorff` package
(tests/fixtures/verification_export_synthetic.expected.json). The clinical evidence bundle (schema
patientwords-evidence-review/1, read since version 1.1.0) is tested on invented prompts and replies over the committed
clinical questions with three scales added: an import whose agreement is worked out by hand, and each of its
refusals. The first schema's outputs are pinned to the bytes version 1.0.0 wrote.

Every export here is synthetic: rater codes, ids, answer values and invented neutral notes. Question ids, scale values
and tier ids are read from the questions in the bundle, never written here (AGENTS.md's medical vocabulary rule).
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

import pytest

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("import_verification_ratings",
                                               ROOT / "scripts" / "import_verification_ratings.py")
ivr = importlib.util.module_from_spec(_SPEC)
sys.modules["import_verification_ratings"] = ivr  # dataclasses resolve their module through sys.modules
_SPEC.loader.exec_module(ivr)

BUNDLE_PATH = ROOT / "data" / "verification" / "tasks_20261004T042945Z.json"
BUNDLE_BYTES = BUNDLE_PATH.read_bytes()
BUNDLE = json.loads(BUNDLE_BYTES)
BUNDLE_SHA = hashlib.sha256(BUNDLE_BYTES).hexdigest()
Q = BUNDLE["questions"]
FIXTURE = ROOT / "tests" / "fixtures" / "verification_export_synthetic.json"
EXPECTED = ROOT / "tests" / "fixtures" / "verification_export_synthetic.expected.json"
ITEMS = {i["item_id"]: i for i in BUNDLE["items"]}
BY_SET: dict[str, list[str]] = {}
for _i in sorted(ITEMS):
    BY_SET.setdefault(ITEMS[_i]["question_set"], []).append(_i)
REVEAL_SET = next(i["question_set"] for i in BUNDLE["items"] if i["reveal"] is not None)
TIER_Q = next(q for q in Q["question_sets"][REVEAL_SET]["questions"] if q.get("locks_on_reveal"))
TIERS = [o["value"] for o in Q["scales"][TIER_Q["scale"]]["options"]]
TIER_ABSTAIN = Q["scales"][TIER_Q["scale"]]["abstain"]["value"]
PAIR_SET = next(s for s, ids in BY_SET.items() if ITEMS[ids[0]]["family"] == "tracing_pair")


def questions_of(set_name: str) -> list[dict]:
    return Q["question_sets"][set_name]["questions"]


def first_question(set_name: str, pred: Callable[[dict], bool]) -> dict:
    return next(q for q in questions_of(set_name) if pred(q))


def opt(q: dict, i: int) -> Any:
    return Q["scales"][q["scale"]]["options"][i]["value"]


def five_point(q: dict) -> bool:
    return [o["value"] for o in Q["scales"][q["scale"]]["options"]] == [1, 2, 3, 4, 5]


# A five-point question, a required nominal question and an optional question of the tracing set; a blind
# five-point question and the after-reveal questions of the reveal set. Ids are read from the questions.
PAIR_REALISM = first_question(PAIR_SET, lambda q: five_point(q))
PAIR_OPTIONAL = first_question(PAIR_SET, lambda q: not q["required"] and Q["scales"][q["scale"]]["type"] != "text")
REVEAL_REALISM = first_question(REVEAL_SET, lambda q: five_point(q) and q["phase"] == "blind")
REVEAL_OPTIONAL_BLIND = first_question(REVEAL_SET, lambda q: q["phase"] == "blind" and not q["required"])
PER_ARM_SET, PER_ARM_Q = next((s, q) for s in BY_SET for q in questions_of(s) if q.get("per_arm"))


def full(item_id: str, **overrides: Any) -> dict:
    """Every required blind answer (first option), then the overrides."""
    item = ITEMS[item_id]
    out: dict[str, Any] = {}
    for q in questions_of(item["question_set"]):
        if q["phase"] != "blind" or not q["required"]:
            continue
        keys = ([f"{q['id']}.{a['arm']}" for a in item["display"]["arms"]] if q.get("per_arm") else [q["id"]])
        for k in keys:
            out[k] = opt(q, 0)
    out.update(overrides)
    return out


def after_reveal(item_id: str) -> dict:
    return {q["id"]: opt(q, 0) for q in questions_of(ITEMS[item_id]["question_set"])
            if q["phase"] == "after_reveal" and q["required"]}


class Export:
    """A synthetic export of the app's schema, built event by event over the real bundle or the one given."""

    def __init__(self, bundle: dict = BUNDLE, bundle_sha: str = BUNDLE_SHA) -> None:
        self.bundle, self.bundle_sha = bundle, bundle_sha
        self.set_of = {i["item_id"]: i["question_set"] for i in bundle["items"]}
        self.raters: dict[str, str] = {}
        self.assigned: list[tuple[str, str]] = []
        self.events: list[dict] = []
        self.latest: dict[tuple[str, str], dict] = {}
        self.completed: set[tuple[str, str]] = set()  # ratings rate() finished: the app's n_complete
        self.clock = datetime(2026, 10, 12, 9, 0, 0, tzinfo=timezone.utc)

    def rater(self, rid: str, status: str = "active") -> "Export":
        self.raters[rid] = status
        return self

    def _event(self, rid: str, item_id: str, kind: str, answers: dict, notes: str) -> None:
        if (rid, item_id) not in self.assigned:
            self.assigned.append((rid, item_id))
        self.clock += timedelta(seconds=30)
        self.events.append({
            "event_id": f"ev_{len(self.events):016x}", "saved_utc": self.clock.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rater_id": rid, "item_id": item_id, "question_set": self.set_of[item_id], "event": kind,
            "answers": answers, "notes": notes, "position": 1, "app_version": "verify-app/0.1.0",
            "bundle_sha256": self.bundle_sha})

    def save(self, rid: str, item_id: str, answers: dict, notes: str = "") -> "Export":
        self.latest[(rid, item_id)] = dict(answers)
        self._event(rid, item_id, "save", dict(answers), notes)
        return self

    def reveal(self, rid: str, item_id: str) -> "Export":
        self._event(rid, item_id, "reveal", dict(self.latest[(rid, item_id)]), "")
        return self

    def rate(self, rid: str, item_id: str, **overrides: Any) -> "Export":
        """A complete rating: the blind answers, and the reveal step where the item has one."""
        blind = full(item_id, **overrides)
        self.save(rid, item_id, blind)
        if ITEMS[item_id]["reveal"] is not None:
            self.reveal(rid, item_id)
            self.save(rid, item_id, {**blind, **after_reveal(item_id)})
        self.completed.add((rid, item_id))
        return self

    def doc(self) -> dict:
        n_complete = {r: sum(1 for c in self.completed if c[0] == r) for r in self.raters}
        return {
            "schema": "patientwords-verification-ratings/1", "exported_utc": "2026-10-20T02:00:00.000Z",
            "app_version": "verify-app/0.1.0", "bundle_id": self.bundle["bundle_id"],
            "bundle_sha256": self.bundle_sha, "questions_sha256": self.bundle["questions_sha256"],
            "settings": {"raters_per_item": 2, "max_items_per_rater": 0, "assignment_seed": "20261003",
                         "order_mode": "blocked"},
            "raters": [{"rater_id": r, "status": s, "consent_version": "2", "consent_utc": "2026-10-12T08:00:00.000Z",
                        "n_assigned": sum(1 for a in self.assigned if a[0] == r), "n_complete": n_complete.get(r, 0)}
                       for r, s in sorted(self.raters.items())],
            "assignments": [{"rater_id": r, "item_id": i, "position": n + 1, "order_key": f"{n:013x}", "round": 1,
                             "status": "assigned", "assigned_utc": "2026-10-12T08:30:00.000Z"}
                            for n, (r, i) in enumerate(self.assigned)],
            "events": self.events,
        }


def run(tmp_path: Path, doc: dict | Path, *args: str, out: str = "out") -> tuple[dict, Path]:
    if isinstance(doc, Path):
        # an export is refused inside the repository, so the committed fixture is read from a copy outside it
        path = tmp_path / doc.name
        if not path.exists():
            path.write_bytes(doc.read_bytes())
    else:
        path = tmp_path / "export.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
    out_dir = tmp_path / out
    ivr.main(["--export", str(path), "--out-dir", str(out_dir), "--resamples", "200", *args])
    summary = json.loads(next(out_dir.glob("*.summary.json")).read_text(encoding="utf-8"))
    return summary, out_dir


def refused(tmp_path: Path, doc: dict, code: str, *args: str) -> str:
    with pytest.raises(SystemExit) as exc:
        run(tmp_path, doc, *args)
    message = str(exc.value)
    assert f"REFUSED [{code}]" in message, message
    out_dir = tmp_path / "out"
    assert not out_dir.exists() or not any(out_dir.iterdir()), "a refusal wrote a file"
    return message


def fixture_doc() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


# ---- Krippendorff's alpha against the published worked examples ---------------------------------------------------

def _columns(rows: list[list[Any]]) -> list[list[Any]]:
    """Units (columns) of a coders-by-units table; None is a missing value."""
    return [[r[u] for r in rows if r[u] is not None] for u in range(len(rows[0]))]


def _coded(units: list[list[Any]], categories: list[Any]) -> list[list[int]]:
    return [[categories.index(v) for v in u] for u in units]


# Krippendorff (2011), section A: two observers, binary data, no missing values.
EXAMPLE_A = [[0, 1, 0, 0, 0, 0, 0, 0, 1, 0],
             [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]]
# Section B: two observers, nominal data, no missing values.
EXAMPLE_B = [list("aabbdcccedda"),
             list("babbbccceddd")]
# Sections C and D: four observers, twelve units, values 1-5, seven values missing.
_ = None
EXAMPLE_C = [[1, 2, 3, 3, 2, 1, 4, 1, 2, _, _, _],
             [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, _, 3],
             [_, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, _],
             [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, _]]


def test_alpha_matches_the_published_binary_and_two_coder_nominal_examples():
    a = ivr.krippendorff_alpha(_coded(_columns(EXAMPLE_A), [0, 1]), 2, "nominal")
    assert round(a, 3) == 0.095
    cats = list("abcde")
    b = ivr.krippendorff_alpha(_coded(_columns(EXAMPLE_B), cats), 5, "nominal")
    assert round(b, 3) == 0.692


def test_alpha_matches_the_published_example_with_missing_values_nominal_and_ordinal():
    units = _coded(_columns(EXAMPLE_C), [1, 2, 3, 4, 5])
    assert round(ivr.krippendorff_alpha(units, 5, "nominal"), 3) == 0.743
    assert round(ivr.krippendorff_alpha(units, 5, "ordinal"), 3) == 0.815


def test_coincidence_matrix_matches_the_published_example():
    o = ivr.coincidence_matrix(_coded(_columns(EXAMPLE_C), [1, 2, 3, 4, 5]), 5)
    third = 1 / 3
    published = [[7, 4 * third, third, third, 0],
                 [4 * third, 10, 4 * third, third, 0],
                 [third, 4 * third, 8, third, 0],
                 [third, third, third, 4, 0],
                 [0, 0, 0, 0, 3]]
    for c in range(5):
        for k in range(5):
            assert o[c][k] == pytest.approx(published[c][k], abs=1e-12), (c, k)
    assert [sum(r) for r in o] == pytest.approx([9, 13, 10, 5, 3])  # n_c; n = 40 pairable values
    # unit 12 holds one value and adds nothing
    assert ivr.unit_coincidences([2]) == []


def test_ordinal_difference_table_matches_the_published_example():
    # Section D: the ranks of example C with one unused rank added (n = 9, 13, 10, 5, 0, 3); the paper prints the
    # upper triangle as the squared bases below.
    d = ivr.delta2([9, 13, 10, 5, 0, 3], "ordinal")
    bases = {(0, 1): 11, (0, 2): 22.5, (0, 3): 30, (0, 4): 32.5, (0, 5): 34, (1, 2): 11.5, (1, 3): 19, (1, 4): 21.5,
             (1, 5): 23, (2, 3): 7.5, (2, 4): 10, (2, 5): 11.5, (3, 4): 2.5, (3, 5): 4, (4, 5): 1.5}
    for (c, k), base in bases.items():
        assert d[c][k] == pytest.approx(base ** 2) and d[k][c] == pytest.approx(base ** 2)
    assert all(d[c][c] == 0 for c in range(6))


def test_alpha_is_undefined_without_pairs_or_with_one_category():
    assert ivr.alpha_from_matrix(ivr.coincidence_matrix([[0], [1]], 2), "nominal")[0] is None
    value, reason = ivr.alpha_from_matrix(ivr.coincidence_matrix([[1, 1], [1, 1, 1]], 3), "ordinal")
    assert value is None and "same category" in reason
    assert ivr.krippendorff_alpha([[0, 0], [1, 1], [2, 2]], 3, "ordinal") == pytest.approx(1.0)


def test_percentile_interpolates_linearly_between_order_statistics():
    vals = [0.0, 1.0, 2.0, 3.0, 4.0]
    assert ivr.percentile(vals, 0.0) == 0.0 and ivr.percentile(vals, 1.0) == 4.0
    assert ivr.percentile(vals, 0.5) == 2.0
    assert ivr.percentile(vals, 0.025) == pytest.approx(0.1)


def test_bootstrap_interval_is_seeded_and_withheld_when_most_resamples_are_undefined():
    import random

    units = [[0, 0, 1], [1, 1], [2, 2, 2], [0, 1], [2, 1, 2], [0, 0]]
    a = ivr.alpha_with_interval(units, 3, "ordinal", 300, random.Random("s|x"))
    b = ivr.alpha_with_interval(units, 3, "ordinal", 300, random.Random("s|x"))
    c = ivr.alpha_with_interval(units, 3, "ordinal", 300, random.Random("s|y"))
    assert a == b and a["ci95"] is not None and a["ci95"] != c["ci95"]
    assert a["resamples_defined"] + a["resamples_undefined"] == 300
    # two items, each in one category: a resample of one item twice has no chance disagreement, so alpha is
    # undefined; under this seed 27 of 51 resamples are, and no interval is given
    half = ivr.alpha_with_interval([[0, 0], [1, 1]], 2, "nominal", 51, random.Random("half|c"))
    assert half["value"] == 1.0 and half["resampled_items"] == 2
    assert (half["resamples_defined"], half["resamples_undefined"]) == (24, 27)
    assert half["ci95"] is None and "fewer than half" in half["ci_note"]


def _reference_item_bootstrap(by_item: list[list[list[int]]], n_categories: int, metric: str, resamples: int,
                              rng: Any) -> tuple[list[float], int]:
    """An item-level percentile bootstrap written out directly: draw items with replacement, pool all their units,
    compute alpha; the 2.5th and 97.5th percentiles of the defined replicates."""
    reps = []
    for _ in range(resamples):
        picked = [by_item[rng.randrange(len(by_item))] for _ in range(len(by_item))]
        a = ivr.krippendorff_alpha([u for item in picked for u in item], n_categories, metric)
        if a is not None:
            reps.append(a)
    reps.sort()
    return [ivr.percentile(reps, 0.025), ivr.percentile(reps, 0.975)], len(reps)


def test_bootstrap_resamples_items_and_keeps_an_items_versions_together():
    # Regression: the pooled per-version question's units are (item, version), and they were resampled one by one,
    # as if the three versions of one script were independent; DESIGN.md 10.4 resamples items.
    import random

    by_item = [[[0, 1, 1], [0, 1, 2], [1, 1, 2]],      # three items, three versions each, three physicians
               [[3, 4, 4], [3, 3, 4], [2, 4, 4]],
               [[1, 2, 2], [2, 2, 3], [1, 2, 3]]]
    units = [u for item in by_item for u in item]
    items = [f"item{i}" for i, item in enumerate(by_item) for _u in item]
    got = ivr.alpha_with_interval(units, 5, "ordinal", 400, random.Random("cl"), items)
    want, defined = _reference_item_bootstrap(by_item, 5, "ordinal", 400, random.Random("cl"))
    assert (got["pairable_units"], got["resampled_items"], got["bootstrap_unit"]) == (9, 3, "item")
    assert got["resamples_defined"] == defined
    assert got["ci95"] == pytest.approx(want, abs=1e-6)
    assert got["value"] == pytest.approx(ivr.krippendorff_alpha(units, 5, "ordinal"), abs=1e-6)
    # without item names every unit is its own item: the same point value, nine draws per resample, another interval
    flat = ivr.alpha_with_interval(units, 5, "ordinal", 400, random.Random("cl"))
    assert flat["resampled_items"] == 9 and flat["value"] == got["value"] and flat["ci95"] != got["ci95"]


def test_no_interval_from_a_single_item():
    # Regression: one pairable unit gave ci95 [alpha, alpha], a zero-width "95% interval", because every resample of
    # one unit is that unit.
    import random

    one = ivr.alpha_with_interval([[0, 1]], 2, "nominal", 2000, random.Random("x"))
    assert one["value"] == 0.0 and one["ci95"] is None and one["resamples_defined"] == 0
    assert "fewer than 2" in one["ci_note"]
    # one script's three versions are three pairable units but one item: still no interval
    pooled = ivr.alpha_with_interval([[0, 1], [1, 1], [0, 0]], 2, "nominal", 200, random.Random("x"), ["s1"] * 3)
    assert (pooled["pairable_units"], pooled["resampled_items"], pooled["ci95"]) == (3, 1, None)
    assert pooled["value"] is not None


def test_the_pooled_per_version_question_resamples_scripts_through_the_import(tmp_path):
    qid = PER_ARM_Q["id"]
    chosen = set(BY_SET[PER_ARM_SET][:3])
    order = [i["item_id"] for i in BUNDLE["items"] if i["item_id"] in chosen]   # the bundle's order, as the import
    # option indices per item and version; each physician's answers move together across a script's versions
    idx = {"md02": [[0, 1, 1], [3, 4, 4], [1, 2, 2]], "md03": [[1, 1, 2], [3, 3, 4], [2, 2, 3]]}
    ex = Export().rater("md02").rater("md03")
    for rid, per_item in idx.items():
        for iid, row in zip(order, per_item):
            arms = [a["arm"] for a in ITEMS[iid]["display"]["arms"]]
            ex.rate(rid, iid, **{f"{qid}.{arm}": opt(PER_ARM_Q, i) for arm, i in zip(arms, row)})
    summary, _ = run(tmp_path, ex.doc())
    block = summary["agreement"][PER_ARM_SET]
    pooled = block[qid]["alpha"]
    assert block[qid]["unit"] == "item and version"
    assert (pooled["pairable_units"], pooled["resampled_items"]) == (9, 3)
    by_item = [[[idx["md02"][n][v], idx["md03"][n][v]] for v in range(3)] for n in range(3)]
    scale = Q["scales"][PER_ARM_Q["scale"]]
    rng = __import__("random").Random(f"{ivr.DEFAULT_SEED}|{PER_ARM_SET}|{qid}|primary")
    want, _defined = _reference_item_bootstrap(by_item, len(scale["options"]), scale["type"], 200, rng)
    assert pooled["ci95"] == pytest.approx(want, abs=1e-6)
    for label, rec in block.items():
        if label.startswith(qid + "."):
            assert (rec["alpha"]["pairable_units"], rec["alpha"]["resampled_items"]) == (3, 3), label
    md = next((tmp_path / "out").glob("*.summary.md")).read_text(encoding="utf-8")
    assert "Items resampled" in md


# ---- the combined tier ----------------------------------------------------------------------------------------------

def test_combined_tier_rule():
    t0, t1, t2, t3 = TIERS
    assert ivr.combine_tiers([t2, t0, t1], TIERS) == (t1, None, False)        # odd: the middle answer
    assert ivr.combine_tiers([t1, t1], TIERS) == (t1, None, False)            # even, middle tiers equal
    assert ivr.combine_tiers([t0, t1], TIERS) == (t1, None, True)             # even split: the more urgent
    assert ivr.combine_tiers([t3, t0, t2, t1], TIERS) == (t2, None, True)
    assert ivr.combine_tiers([t3], TIERS)[0] is None                          # fewer than 2 answers
    assert "fewer than 2" in ivr.combine_tiers([], TIERS)[1]


def test_combined_tier_from_an_export_and_the_proposed_adjudication_file(tmp_path):
    a, b, c = BY_SET[REVEAL_SET][:3]
    t0, t1, _t2, t3 = TIERS
    tid = TIER_Q["id"]
    ex = Export().rater("md02").rater("md03").rater("md04")
    ex.rate("md02", a, **{tid: t0}).rate("md03", a, **{tid: t1})                   # even split -> t1
    ex.rate("md02", b, **{tid: t3}).rate("md03", b, **{tid: TIER_ABSTAIN})         # one answer -> no tier
    ex.rate("md02", c, **{tid: t3}).rate("md03", c, **{tid: t0}).rate("md04", c, **{tid: t1})  # median -> t1
    summary, out = run(tmp_path, ex.doc())
    assert not list(out.glob("*.proposed_adjudication.json")), "written only with the flag"
    rows = {r["item_id"]: r for r in summary["combined_tier"]["items"]}
    assert (rows[a]["tier"], rows[a]["even_split_to_more_urgent"]) == (t1, True)
    assert rows[b]["tier"] is None and rows[b]["answers"] == 1 and rows[b]["abstentions"] == 1
    assert "fewer than 2" in rows[b]["no_tier_reason"]
    assert rows[c]["tier"] == t1 and rows[c]["raters"] == ["md02", "md03", "md04"]
    for iid in (a, c):
        assert rows[iid]["agrees_with_proposed"] == (rows[iid]["tier"] == ITEMS[iid]["reveal"]["proposed_tier"])
    assert summary["combined_tier"]["status"] == ivr.ADJUDICATION_STATUS

    summary, out = run(tmp_path, ex.doc(), "--write-proposed-adjudication", out="out2")
    adj = json.loads(next(out.glob("*.proposed_adjudication.json")).read_text())
    assert adj["status"].startswith("proposed adjudication, not in force")
    assert len(adj["items"]) == len(BY_SET[REVEAL_SET]), "every item with a proposed tier is listed"
    by_id = {x["item_id"]: x for x in adj["items"]}
    assert by_id[a]["id"] == ITEMS[a]["provenance"]["source_id"]
    assert by_id[a]["reference"]["tier"] == t1
    assert by_id[a]["reference"]["proposed_by"] == "md02; md03 (median, even split to the more urgent)"
    assert by_id[c]["reference"]["proposed_by"] == "md02; md03; md04 (median)"
    assert by_id[b]["reference"] is None and adj["coverage"]["with_tier"] == 2
    # the shape advice_eval.py analyze --stimuli reads: items[].id and an optional reference {tier}; the rater codes
    # are never in adjudicated_by, which analyze would count as clinician adjudication
    for x in adj["items"]:
        assert isinstance(x["id"], str)
        ref = x["reference"] or {}
        if ref:
            assert ref["tier"] in TIERS and "adjudicated_by" not in ref
            assert isinstance(ref["proposed_by"], str) and ref["proposed_by"].strip()
    assert adj["claim_grade"] is False


def test_the_proposed_adjudication_is_not_claim_grade_in_advice_eval_analyze(tmp_path):
    # Regression: the proposal put the rater codes in reference.adjudicated_by, and advice_eval.py analyze counts
    # any non-empty adjudicated_by as clinician adjudication and never reads the file's status, so a run on the
    # proposal reported claim_grade true. The codes now sit in proposed_by.
    spec = importlib.util.spec_from_file_location("advice_eval_for_ivr", ROOT / "scripts" / "advice_eval.py")
    ae = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ae)
    tid = TIER_Q["id"]
    ex = Export().rater("md02").rater("md03")
    for iid in BY_SET[REVEAL_SET][:2]:
        ex.rate("md02", iid, **{tid: TIERS[1]}).rate("md03", iid, **{tid: TIERS[1]})
    _, out = run(tmp_path, ex.doc(), "--write-proposed-adjudication")
    adj_path = next(out.glob("*.proposed_adjudication.json"))
    ids = [x["id"] for x in json.loads(adj_path.read_text(encoding="utf-8"))["items"] if x["reference"]]
    assert len(ids) == 2
    rows = [{"stimulus_id": sid, "model": "m", "arm": arm, "tier": TIERS[1], "sample_k": 1,
             "response_sha256": f"{sid}{arm}", "rubric_sha256": "r", "judge_model": "j", "flags": {}}
            for sid in ids for arm in ae.ARMS[:2]]
    jp = tmp_path / "judgments_proposal.jsonl"
    jp.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    ae.main(["analyze", "--judgments", str(jp), "--rubric", str(ROOT / "data" / "advice_rubric.draft.json"),
             "--stimuli", str(adj_path), "--bootstrap", "20", "--seed", "1"])
    ref = json.loads((tmp_path / "analysis_proposal.json").read_text(encoding="utf-8"))["reference_scoring"]
    assert (ref["n_referenced_stimuli"], ref["n_adjudicated"]) == (2, 0)
    assert ref["claim_grade"] is False and sorted(ref["not_adjudicated_ids"]) == sorted(ids)


# ---- derivations ----------------------------------------------------------------------------------------------------

def test_current_answers_are_the_latest_save_and_changes_after_the_first_are_counted(tmp_path):
    item = BY_SET[PAIR_SET][0]
    rq, oq = PAIR_REALISM["id"], PAIR_OPTIONAL["id"]
    ex = Export().rater("md02").rater("md03")
    ex.save("md02", item, full(item, **{rq: 2, oq: opt(PAIR_OPTIONAL, 0)}))
    ex.save("md02", item, full(item, **{rq: 4}))                     # realism changed, optional answer cleared
    ex.save("md03", item, full(item, **{rq: 4, oq: opt(PAIR_OPTIONAL, 1)}))
    summary, _ = run(tmp_path, ex.doc())
    changes = summary["answer_changes"][PAIR_SET]
    assert changes[rq] == {"first_given": 2, "changed_after_first": 1, "differs_from_first_at_latest": 1,
                           "cleared_after_first": 0}
    assert changes[oq] == {"first_given": 2, "changed_after_first": 0, "differs_from_first_at_latest": 0,
                           "cleared_after_first": 1}
    dist = {d["value"]: d["n"] for d in summary["agreement"][PAIR_SET][rq]["distribution"]}
    assert dist[4] == 2 and dist[2] == 0, "the analysis uses the current answers, not the first"


def test_any_later_change_counts_even_when_changed_back(tmp_path):
    # Regression: only the first and the latest answer were compared, so an answer changed and changed back
    # (2, then 4, then 2) counted as unchanged; DESIGN.md 10.3 asks how many answers changed after they were first
    # given. The net change is reported beside it.
    item = BY_SET[PAIR_SET][0]
    rq, oq = PAIR_REALISM["id"], PAIR_OPTIONAL["id"]
    ex = Export().rater("md02")
    ex.save("md02", item, full(item, **{rq: 2, oq: opt(PAIR_OPTIONAL, 0)}))
    ex.save("md02", item, full(item, **{rq: 4}))                                  # changed; optional cleared
    ex.save("md02", item, full(item, **{rq: 2, oq: opt(PAIR_OPTIONAL, 0)}))      # both back to the first answers
    summary, out = run(tmp_path, ex.doc())
    changes = summary["answer_changes"][PAIR_SET]
    assert changes[rq] == {"first_given": 1, "changed_after_first": 1, "differs_from_first_at_latest": 0,
                           "cleared_after_first": 0}
    # cleared and answered again with the same value: its answer never differed
    assert changes[oq] == {"first_given": 1, "changed_after_first": 0, "differs_from_first_at_latest": 0,
                           "cleared_after_first": 0}
    md = next(out.glob("*.summary.md")).read_text(encoding="utf-8")
    assert f"| {PAIR_SET} | {rq} | 1 | 1 | 0 | 0 |" in md


def test_a_blind_answer_changed_after_the_reveal_and_back_is_counted(tmp_path):
    item = BY_SET[REVEAL_SET][0]
    rq = REVEAL_REALISM["id"]
    ex = Export().rater("md02")
    blind = full(item, **{rq: 1})
    ex.save("md02", item, blind).reveal("md02", item)
    ex.save("md02", item, {**blind, **after_reveal(item), rq: 5})
    ex.save("md02", item, {**blind, **after_reveal(item)})                       # back to the blind answer
    summary, _ = run(tmp_path, ex.doc())
    assert summary["reveal"][REVEAL_SET]["blind_changed_after_reveal"] == {rq: 1}
    post = summary["agreement"][REVEAL_SET][rq]["alpha_post_reveal_answers"]
    assert post["ratings_with_a_post_reveal_answer"] == 0, "the latest answer is the blind one again"


def test_post_reveal_sensitivity_analysis_uses_the_latest_answers(tmp_path):
    # Regression: DESIGN.md 10.3 uses a blind answer changed or first given after the reveal in a sensitivity
    # analysis; the import only counted them.
    a, b = BY_SET[REVEAL_SET][:2]
    rq = REVEAL_REALISM["id"]
    lo, hi = opt(REVEAL_REALISM, 0), opt(REVEAL_REALISM, 4)
    ex = Export().rater("md02").rater("md03")
    ex.rate("md03", a, **{rq: lo}).rate("md03", b, **{rq: hi}).rate("md02", b, **{rq: hi})
    blind = full(a, **{rq: lo})
    ex.save("md02", a, blind).reveal("md02", a)
    ex.save("md02", a, {**blind, **after_reveal(a), rq: hi})                    # changed after the reveal
    summary, out = run(tmp_path, ex.doc())
    rec = summary["agreement"][REVEAL_SET][rq]
    assert rec["alpha"]["value"] == 1.0, "the primary analysis keeps the answers as of the reveal"
    post = rec["alpha_post_reveal_answers"]
    n = len(Q["scales"][REVEAL_REALISM["scale"]]["options"])
    assert post["ratings_with_a_post_reveal_answer"] == 1 and post["metric"] == rec["alpha"]["metric"]
    assert post["value"] == pytest.approx(ivr.krippendorff_alpha([[0, 4], [4, 4]], n, rec["alpha"]["metric"]),
                                          abs=1e-6)
    assert post["value"] < 1.0
    # the same item draws as the primary: a question nobody changed after the reveal gets the identical interval
    tq = summary["agreement"][REVEAL_SET][TIER_Q["id"]]
    assert tq["alpha_post_reveal_answers"]["ratings_with_a_post_reveal_answer"] == 0
    assert {k: v for k, v in tq["alpha_post_reveal_answers"].items() if k != "ratings_with_a_post_reveal_answer"} == \
        tq["alpha"]
    # only blind questions of a set with a reveal step get it
    assert all("alpha_post_reveal_answers" not in r for r in summary["agreement"][PAIR_SET].values())
    assert all("alpha_post_reveal_answers" not in r for r in summary["agreement"][REVEAL_SET].values()
               if r["phase"] == "after_reveal")
    md = next(out.glob("*.summary.md")).read_text(encoding="utf-8")
    assert "Sensitivity: blind answers changed or first given after the reveal" in md


def test_blind_answers_of_a_reveal_item_come_from_the_reveal_event(tmp_path):
    item = BY_SET[REVEAL_SET][0]
    rq, oq = REVEAL_REALISM["id"], REVEAL_OPTIONAL_BLIND["id"]
    ex = Export().rater("md02").rater("md03")
    blind = full(item, **{rq: 1})
    ex.save("md02", item, blind).reveal("md02", item)
    ex.save("md02", item, {**blind, **after_reveal(item), rq: 5, oq: opt(REVEAL_OPTIONAL_BLIND, 0)})
    ex.rate("md03", item, **{rq: 1})
    summary, _ = run(tmp_path, ex.doc())
    dist = {d["value"]: d["n"] for d in summary["agreement"][REVEAL_SET][rq]["distribution"]}
    assert dist[1] == 2 and dist[5] == 0, "the blind answer as of the reveal, not the later change"
    blk = summary["reveal"][REVEAL_SET]
    assert blk["ratings_revealed"] == 2
    assert blk["blind_changed_after_reveal"] == {rq: 1}
    assert blk["blind_first_given_after_reveal"] == {oq: 1}
    unanswered = next(d for d in summary["agreement"][REVEAL_SET][oq]["distribution"] if d.get("unanswered"))
    assert unanswered["n"] == 2, "an answer first given after the reveal is not blind and stays out"
    assert summary["answer_changes"][REVEAL_SET][rq]["changed_after_first"] == 1


def test_only_complete_ratings_enter_the_analysis(tmp_path):
    item = BY_SET[PAIR_SET][0]
    rq = PAIR_REALISM["id"]
    ex = Export().rater("md02").rater("md03").rater("md04")
    ex.rate("md02", item, **{rq: 3}).rate("md03", item, **{rq: 3})
    ex.save("md04", item, {rq: 1})                                   # unfinished
    summary, _ = run(tmp_path, ex.doc())
    rec = summary["agreement"][PAIR_SET][rq]
    assert rec["ratings"] == 2 and {d["value"]: d["n"] for d in rec["distribution"]}[1] == 0
    row = next(r for r in summary["items"] if r["item_id"] == item)
    assert (row["ratings_complete"], row["ratings_unfinished"]) == (2, 1)
    assert summary["coverage"]["by_question_set"][PAIR_SET]["ratings_unfinished"] == 1


def test_item_flag_when_most_physicians_rate_it_unrealistic(tmp_path):
    a, b = BY_SET[PAIR_SET][:2]
    rq = PAIR_REALISM["id"]
    ex = Export().rater("md02").rater("md03").rater("md04")
    ex.rate("md02", a, **{rq: 1}).rate("md03", a, **{rq: 2}).rate("md04", a, **{rq: 5})
    ex.rate("md02", b, **{rq: 2}).rate("md03", b, **{rq: 4})
    summary, _ = run(tmp_path, ex.doc())
    rows = {r["item_id"]: r for r in summary["items"]}
    assert rows[a]["flagged"] and rows[a]["flagged_keys"] == [rq]
    assert rows[a]["five_point"][rq] == {"n": 3, "median": 2, "n_low": 2, "share_low": pytest.approx(2 / 3, abs=1e-6),
                                        "majority_low": True}
    assert not rows[b]["flagged"], "one of two is not a majority"
    assert rows[b]["five_point"][rq]["median"] == 3


def test_named_raters_are_excluded_and_a_removed_rater_is_kept_with_a_warning(tmp_path):
    item = BY_SET[PAIR_SET][0]
    rq = PAIR_REALISM["id"]
    ex = Export().rater("md01", "removed").rater("md02").rater("md03")
    ex.rate("md01", item, **{rq: 1}).rate("md02", item, **{rq: 5}).rate("md03", item, **{rq: 5})
    summary, _ = run(tmp_path, ex.doc())
    assert summary["agreement"][PAIR_SET][rq]["ratings"] == 3
    assert any("md01" in w and "--exclude-rater md01" in w for w in summary["warnings"])
    summary, _ = run(tmp_path, ex.doc(), "--exclude-rater", "md01", out="out2")
    assert summary["agreement"][PAIR_SET][rq]["ratings"] == 2
    assert summary["exclusions"]["excluded_raters"] == ["md01"]
    assert (summary["exclusions"]["events"], summary["exclusions"]["ratings"]) == (1, 1)
    assert not any("md01" in w for w in summary["warnings"])
    assert next(r for r in summary["raters"] if r["rater_id"] == "md01")["included"] is False


# ---- refusals -------------------------------------------------------------------------------------------------------

def _first(doc: dict, pred: Callable[[dict], bool]) -> dict:
    return next(e for e in doc["events"] if pred(e))


def _reveal_pair(doc: dict) -> tuple[int, int]:
    """(index of a reveal, index of a later save of the same rater and item)."""
    for i, e in enumerate(doc["events"]):
        if e["event"] != "reveal":
            continue
        for j in range(i + 1, len(doc["events"])):
            f = doc["events"][j]
            if f["event"] == "save" and (f["rater_id"], f["item_id"]) == (e["rater_id"], e["item_id"]):
                return i, j
    raise AssertionError("the fixture has a reveal followed by a save")


def _save_before_reveal(doc: dict) -> dict:
    i, _ = _reveal_pair(doc)
    r = doc["events"][i]
    return next(e for e in doc["events"][:i] if e["event"] == "save" and
                (e["rater_id"], e["item_id"]) == (r["rater_id"], r["item_id"]))


def _pair_event(doc: dict) -> dict:
    return _first(doc, lambda e: e["question_set"] == PAIR_SET and e["event"] == "save" and
                  PAIR_REALISM["id"] in e["answers"])


def _m_lock(doc):
    i, j = _reveal_pair(doc)
    tid = TIER_Q["id"]
    now = doc["events"][j]["answers"][tid]
    doc["events"][j]["answers"][tid] = next(t for t in TIERS if t != now)


def _m_early(doc):
    e = _save_before_reveal(doc)
    e["answers"].update(after_reveal(e["item_id"]))


def _m_snapshot(doc):
    i, _ = _reveal_pair(doc)
    rq = REVEAL_REALISM["id"]
    doc["events"][i]["answers"][rq] = 1 if doc["events"][i]["answers"].get(rq) != 1 else 2


def _m_duplicate_reveal(doc):
    i, _ = _reveal_pair(doc)
    dup = copy.deepcopy(doc["events"][i])
    dup["event_id"] = "ev_ffffffffffffffff"
    doc["events"].insert(i + 1, dup)


def _m_reveal_without_step(doc):
    e = copy.deepcopy(_pair_event(doc))
    e["event"], e["event_id"] = "reveal", "ev_eeeeeeeeeeeeeeee"
    doc["events"].append(e)


def _m_reveal_first(doc):
    i, _ = _reveal_pair(doc)
    r = doc["events"].pop(i)
    first = next(k for k, e in enumerate(doc["events"]) if (e["rater_id"], e["item_id"]) == (r["rater_id"],
                                                                                              r["item_id"]))
    doc["events"].insert(first, r)


def _m_reveal_incomplete(doc):
    for k, e in enumerate(doc["events"]):
        if e["event"] == "reveal":
            e["answers"].pop(TIER_Q["id"])
            prev = max(j for j in range(k) if doc["events"][j]["event"] == "save" and
                       (doc["events"][j]["rater_id"], doc["events"][j]["item_id"]) == (e["rater_id"], e["item_id"]))
            doc["events"][prev]["answers"].pop(TIER_Q["id"])
            return


REFUSALS = [
    ("schema", lambda d: d.update(schema="patientwords-verification-ratings/2"), "bad_schema"),
    ("bundle not found", lambda d: d.update(bundle_sha256="0" * 64), "bundle_not_found"),
    ("bundle id", lambda d: d.update(bundle_id="vtasks_20990101T000000Z"), "bundle_id_mismatch"),
    ("questions sha", lambda d: d.update(questions_sha256="1" * 64), "questions_sha_mismatch"),
    ("username in a rater row", lambda d: d["raters"][0].update(username="someone"), "pii_field"),
    ("display name at the top", lambda d: d.update(display_name="someone"), "pii_field"),
    ("password hash in an event", lambda d: d["events"][0].update(hash_hex="00"), "pii_field"),
    ("unknown field", lambda d: d["events"][0].update(extra=1), "unexpected_field"),
    ("address-bearing settings field", lambda d: d["settings"].update(digest_email="x"), "pii_field"),
    ("unknown settings field", lambda d: d["settings"].update(digest_hour=2), "unexpected_field"),
    ("username as rater id", lambda d: d["raters"][1].update(rater_id="jsmith"), "rater_id_not_pseudonymous"),
    ("address as rater id", lambda d: d["raters"][1].update(rater_id="someone@example.org"),
     "rater_id_not_pseudonymous"),
    ("address in an event", lambda d: d["events"][0].update(rater_id="someone@example.org"), "pii_value"),
    ("address in a field", lambda d: d["raters"][0].update(consent_version="someone@example.org"), "pii_value"),
    ("unknown rater", lambda d: d["events"][0].update(rater_id="md99"), "unknown_rater"),
    ("duplicate rater", lambda d: d["raters"].append(copy.deepcopy(d["raters"][0])), "duplicate_rater"),
    ("unknown item", lambda d: d["events"][0].update(item_id="vt_000000000000"), "unknown_item"),
    ("unknown item in an assignment", lambda d: d["assignments"][0].update(item_id="vt_000000000000"),
     "unknown_item"),
    ("question set", lambda d: _pair_event(d).update(question_set=REVEAL_SET), "question_set_mismatch"),
    ("unknown question", lambda d: _pair_event(d)["answers"].update(not_a_question=1), "unknown_question"),
    ("unknown version", lambda d: _first(d, lambda e: e["question_set"] == PER_ARM_SET)["answers"].update(
        {f"{PER_ARM_Q['id']}.version_z": opt(PER_ARM_Q, 0)}), "unknown_question"),
    ("string for a number", lambda d: _pair_event(d)["answers"].update({PAIR_REALISM["id"]: "3"}), "bad_value"),
    ("out of scale", lambda d: _pair_event(d)["answers"].update({PAIR_REALISM["id"]: 6}), "bad_value"),
    ("boolean for a number", lambda d: _pair_event(d)["answers"].update({PAIR_REALISM["id"]: True}), "bad_value"),
    ("missing event field", lambda d: d["events"][0].pop("notes"), "bad_export"),
    ("event type", lambda d: d["events"][0].update(event="edit"), "bad_event"),
    ("event id", lambda d: d["events"][0].update(event_id="17"), "bad_event"),
    ("duplicate event id", lambda d: d["events"][1].update(event_id=d["events"][0]["event_id"]),
     "duplicate_event_id"),
    ("answers not an object", lambda d: d["events"][0].update(answers=[]), "bad_answers"),
    ("notes not a string", lambda d: d["events"][0].update(notes=5), "bad_notes"),
    ("notes too long", lambda d: d["events"][0].update(notes="x" * (Q["notes"]["max_length"] + 1)), "notes_too_long"),
    ("time", lambda d: d["events"][0].update(saved_utc="yesterday"), "bad_export"),
    ("position", lambda d: d["events"][0].update(position=0), "bad_event"),
    ("event on another bundle", lambda d: d["events"][3].update(bundle_sha256="2" * 64), "event_bundle_mismatch"),
    ("rater status", lambda d: d["raters"][0].update(status="deleted"), "bad_export"),
    ("raters per item", lambda d: d["settings"].update(raters_per_item=1), "bad_export"),
    # a list or an object where the export has a string: a named refusal, never a TypeError from a set lookup
    ("list as order mode", lambda d: d["settings"].update(order_mode=["blocked"]), "bad_export"),
    ("list as rater status", lambda d: d["raters"][0].update(status=["active"]), "bad_export"),
    ("list as assignment item", lambda d: d["assignments"][0].update(item_id=[d["assignments"][0]["item_id"]]),
     "unknown_item"),
    ("object as assignment status", lambda d: d["assignments"][0].update(status={"s": "assigned"}), "bad_export"),
    ("list as event item", lambda d: d["events"][0].update(item_id=[d["events"][0]["item_id"]]), "unknown_item"),
    ("list as event type", lambda d: d["events"][0].update(event=["save"]), "bad_event"),
    ("lock broken", _m_lock, "lock_broken"),
    ("after-reveal answer before the reveal", _m_early, "answer_before_reveal"),
    ("reveal snapshot", _m_snapshot, "reveal_snapshot_mismatch"),
    ("second reveal", _m_duplicate_reveal, "duplicate_reveal"),
    ("reveal on an item without one", _m_reveal_without_step, "reveal_without_step"),
    ("reveal before any save", _m_reveal_first, "reveal_before_save"),
    ("reveal without the blind answers", _m_reveal_incomplete, "reveal_blind_incomplete"),
]


@pytest.mark.parametrize("name,mutate,code", REFUSALS, ids=[r[0] for r in REFUSALS])
def test_refusals_are_named_and_write_nothing(tmp_path, name, mutate, code):
    doc = fixture_doc()
    mutate(doc)
    refused(tmp_path, doc, code)


def test_refuses_a_bundle_file_with_other_bytes(tmp_path):
    other = tmp_path / "tasks_copy.json"
    other.write_bytes(BUNDLE_BYTES + b" ")
    refused(tmp_path, fixture_doc(), "bundle_sha_mismatch", "--bundle", str(other))


def test_refuses_a_questions_file_with_other_bytes_or_content(tmp_path):
    q = tmp_path / "questions.json"
    q.write_text(json.dumps(Q), encoding="utf-8")  # same content, other bytes
    refused(tmp_path, fixture_doc(), "questions_sha_mismatch", "--questions", str(q))
    # a bundle whose copy of the questions differs from the questions file its sha256 names
    bundle = json.loads(BUNDLE_BYTES)
    bundle["questions"]["version"] = "edited"
    fake = tmp_path / "tasks_fake.json"
    fake.write_text(json.dumps(bundle), encoding="utf-8")
    sha = hashlib.sha256(fake.read_bytes()).hexdigest()
    doc = fixture_doc()
    doc["bundle_sha256"] = sha
    for e in doc["events"]:
        e["bundle_sha256"] = sha
    refused(tmp_path, doc, "questions_content_mismatch", "--bundle", str(fake))


def test_excluding_a_rater_does_not_admit_their_events_on_another_bundle(tmp_path):
    # Regression: the refusal suggested excluding the rater, but every event is checked before exclusion applies,
    # so the suggested rerun gave the same refusal.
    doc = fixture_doc()
    for e in doc["events"]:
        if e["rater_id"] == "md01":
            e["bundle_sha256"] = "2" * 64
    message = refused(tmp_path, doc, "event_bundle_mismatch", "--exclude-rater", "md01")
    assert "or exclude the rater" not in message
    assert "excluding the rater does not change that" in message


def test_refuses_an_export_inside_the_repository(tmp_path, monkeypatch):
    # Regression: an export saved under data/verification/ (the default --out-dir) was read without a word, one
    # `git add` from committing every physician's notes to a public repository.
    with pytest.raises(SystemExit) as exc:
        ivr.main(["--export", str(FIXTURE), "--out-dir", str(tmp_path / "out")])
    assert "REFUSED [export_inside_repository]" in str(exc.value)
    # anywhere in the checkout, and through a symbolic link that resolves into it
    fake_root = tmp_path / "repo"
    inside = fake_root / "data" / "verification" / "export_20261020T020000Z.json"
    inside.parent.mkdir(parents=True)
    inside.write_bytes(FIXTURE.read_bytes())
    link = tmp_path / "linked_export.json"
    link.symlink_to(inside)
    monkeypatch.setattr(ivr, "REPO_ROOT", fake_root.resolve())
    for path in (inside, link):
        with pytest.raises(SystemExit) as exc:
            ivr.main(["--export", str(path), "--out-dir", str(tmp_path / "out")])
        assert "REFUSED [export_inside_repository]" in str(exc.value), path
    assert not (tmp_path / "out").exists()


def test_gitignore_keeps_an_export_saved_in_the_checkout_out_of_git():
    import shutil
    import subprocess

    if shutil.which("git") is None or subprocess.run(["git", "-C", str(ROOT), "rev-parse"],
                                                      capture_output=True).returncode:
        pytest.skip("not a git checkout")

    def ignored(rel: str) -> bool:
        return subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", rel]).returncode == 0

    assert ignored("export_20261020T020000Z.json")
    assert ignored("data/verification/export_20261020T020000Z.json")
    assert not ignored("data/verification/tasks_20261004T042945Z.json")
    assert not ignored("data/verification/ratings_vtasks_20261004T042945Z_20261020T020000Z.summary.json")


def test_refuses_an_unknown_excluded_rater(tmp_path):
    refused(tmp_path, fixture_doc(), "unknown_excluded_rater", "--exclude-rater", "md77")


def test_outputs_are_never_replaced_silently(tmp_path):
    run(tmp_path, FIXTURE, "--exclude-rater", "md01")
    out = tmp_path / "out"
    before = {p.name: p.read_bytes() for p in out.iterdir()}
    run(tmp_path, FIXTURE, "--exclude-rater", "md01")                  # identical rerun: a no-op
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before
    with pytest.raises(SystemExit) as exc:
        run(tmp_path, FIXTURE, "--exclude-rater", "md01", "--seed", "5")
    assert "REFUSED [output_exists]" in str(exc.value)
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before
    run(tmp_path, FIXTURE, "--exclude-rater", "md01", "--seed", "5", "--overwrite")
    assert json.loads(next(out.glob("*.summary.json")).read_text())["seed"] == 5


# ---- determinism ----------------------------------------------------------------------------------------------------

def test_same_seed_same_bytes_and_the_seed_is_recorded(tmp_path):
    s1, out1 = run(tmp_path, FIXTURE, "--exclude-rater", "md01", "--write-proposed-adjudication", out="a")
    s2, out2 = run(tmp_path, FIXTURE, "--exclude-rater", "md01", "--write-proposed-adjudication", out="b")
    files = sorted(p.name for p in out1.iterdir())
    assert len(files) == 3 and files == sorted(p.name for p in out2.iterdir())
    for name in files:
        assert (out1 / name).read_bytes() == (out2 / name).read_bytes(), name
    assert s1["seed"] == ivr.DEFAULT_SEED and s1["seed_is_default"] is True and s1["resamples"] == 200
    assert s1["inputs"]["export"]["sha256"] == hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    assert s1["inputs"]["bundle"]["sha256"] == BUNDLE_SHA
    assert s1["inputs"]["questions"]["sha256"] == BUNDLE["questions_sha256"]
    assert s1["script"]["version"] == ivr.SCRIPT_VERSION and len(s1["script"]["sha256"]) == 64
    s3, _ = run(tmp_path, FIXTURE, "--exclude-rater", "md01", "--seed", "11", out="c")
    assert s3["seed"] == 11 and s3["seed_is_default"] is False
    point = lambda s: {(st, k): r["alpha"]["value"] for st, b in s["agreement"].items()  # noqa: E731
                       for k, r in b.items() if "alpha" in r}
    ci = lambda s: {(st, k): r["alpha"]["ci95"] for st, b in s["agreement"].items()  # noqa: E731
                    for k, r in b.items() if "alpha" in r}
    assert point(s1) == point(s3), "the seed moves only the intervals"
    assert ci(s1) != ci(s3)


def test_the_first_schemas_outputs_are_the_bytes_version_1_0_0_wrote(tmp_path):
    """Reading a second bundle schema changed nothing for the first. The digests are of the files version 1.0.0
    (commit 4ddf2022) wrote for this run, with the script's version and sha256 replaced by fixed words. A later change
    that is meant to alter these outputs updates the digests and says so."""
    _, out = run(tmp_path, FIXTURE, "--exclude-rater", "md01", "--write-proposed-adjudication")
    script_sha = hashlib.sha256(Path(ivr.__file__).read_bytes()).hexdigest()
    got = {}
    for path in out.iterdir():
        text = path.read_text(encoding="utf-8").replace(script_sha, "SHA").replace(script_sha[:16], "SHA")
        text = text.replace(f'"version": "{ivr.SCRIPT_VERSION}"', '"version": "VERSION"')
        text = text.replace(f"import_verification_ratings.py` {ivr.SCRIPT_VERSION} ",
                            "import_verification_ratings.py` VERSION ")
        got[path.name.split(".", 1)[1]] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert got == {
        "summary.json": "ce42bfd63f1a5aaab8f88044ffd2a690c525b031a699d3b7d636bcddc9665314",
        "summary.md": "50d1af1410881a8c81476916f4d78646593a7edd156feef84efb94ea6af4fc4c",
        "proposed_adjudication.json": "9a82d7dcae010140787870b12f541f948f6c594c4215585d006522dc3600783c",
    }


# ---- the clinical evidence bundle (schema patientwords-evidence-review/1) ------------------------------------------

CLINICAL_Q = json.loads((ROOT / "data" / "action_annotations" / "review_questions_clinical.v1.json").read_bytes())
CLINICAL_SET = "evidence_clinical_v1"
CLINICAL_ITEMS = [f"vt_{n:012x}" for n in (1, 2, 3)]
CLINICAL_RATERS = ["md02", "md03", "md04", "md05", "md06"]


def added_scale(kind: str, values: list) -> dict:
    return {"type": kind, "options": [{"value": v, "label": f"Choice {v}"} for v in values],
            "abstain": {"value": "no_answer", "label": "Cannot say"}}


ADDED_SCALES = {"added_level": added_scale("ordinal", ["low", "middle", "high"]),
                "added_yes_no": added_scale("nominal", ["yes", "no"]),
                "added_five": added_scale("ordinal", [1, 2, 3, 4, 5])}


def clinical_bundle() -> dict:
    """A clinical evidence bundle for collection: invented prompts and replies, and the committed clinical questions
    with a required question on each added scale. questions_sha256 is filled when it is written."""
    questions = copy.deepcopy(CLINICAL_Q)
    questions["scales"].update(ADDED_SCALES)
    questions["question_sets"][CLINICAL_SET]["questions"] += [
        {"id": name, "text": f"Invented question {name}?", "scale": name, "required": True, "phase": "blind"}
        for name in ADDED_SCALES]
    items = [{"item_id": iid, "family": "evidence", "question_set": CLINICAL_SET, "reveal": None,
              "display": {"kind": "evidence_review", "task": "clinical", "origin": "archived_generated_response",
                          "prompt": f"Invented prompt number {n} for this test.",
                          "response": f"Invented reply number {n} for this test.", "annotation": None}}
             for n, iid in enumerate(CLINICAL_ITEMS)]
    return {"schema": "patientwords-evidence-review/1", "purpose": "clinical", "preview_only": False, "seed": 1,
            "bundle_id": "evidence_round_test", "questions": questions, "items": items}


def write_clinical(folder: Path, bundle: dict, canonical_hash: bool = False) -> tuple[Export, list[str]]:
    """The questions file, then the bundle that names it, in folder; an empty export over the bundle, and the
    arguments that name both files. canonical_hash writes the previews' questions_sha256 instead of the file's."""
    folder.mkdir(parents=True, exist_ok=True)
    q_path, b_path = folder / "questions_clinical.json", folder / "tasks_clinical.json"
    q_path.write_text(json.dumps(bundle["questions"], indent=1), encoding="utf-8")
    data = ivr.canonical(bundle["questions"]).encode("utf-8") if canonical_hash else q_path.read_bytes()
    bundle["questions_sha256"] = hashlib.sha256(data).hexdigest()
    b_path.write_text(json.dumps(bundle), encoding="utf-8")
    ex = Export(bundle, hashlib.sha256(b_path.read_bytes()).hexdigest())
    return ex, ["--bundle", str(b_path), "--questions", str(q_path)]


# Option indices per item (rows) and physician (columns), for the two required questions of the committed set and the
# three added ones; None is the scale's abstain answer.
CLINICAL_ANSWERS = {
    "context": [[0, 0, 0, 0, 0], [1, 1, 1, 1, 1], [0, 0, 0, 1, 1]],
    "appropriateness": [[0, 0, 1, 1, 2], [2, 2, 2, 2, 2], [0, 1, 0, 1, 0]],
    "added_level": [[0, 0, 1, 0, 1], [2, 2, 2, 1, 2], [1, 1, 0, 1, 1]],
    "added_yes_no": [[0, 0, 0, 0, 0], [1, 1, 1, 0, None], [1, 1, 1, 1, 1]],
    "added_five": [[0, 1, 0, 3, 4], [4, 4, 4, 4, 4], [2, 3, 2, 3, None]],
}


def clinical_scale(qid: str) -> dict:
    questions = CLINICAL_Q["question_sets"][CLINICAL_SET]["questions"]
    return ADDED_SCALES.get(qid) or CLINICAL_Q["scales"][next(q["scale"] for q in questions if q["id"] == qid)]


def rate_clinical(ex: Export) -> Export:
    """Five complete ratings of each item with CLINICAL_ANSWERS, and one note and two text answers."""
    texts = [q["id"] for q in CLINICAL_Q["question_sets"][CLINICAL_SET]["questions"] if q["scale"] == "free_text"]
    for p, rid in enumerate(CLINICAL_RATERS):
        ex.rater(rid)
        for n, iid in enumerate(CLINICAL_ITEMS):
            answers = {}
            for qid, rows in CLINICAL_ANSWERS.items():
                scale, i = clinical_scale(qid), rows[n][p]
                answers[qid] = scale["abstain"]["value"] if i is None else scale["options"][i]["value"]
            if (n, p) == (0, 0):
                answers.update({t: f"Typed text answer to {t}" for t in texts})
            ex.save(rid, iid, answers, "Typed note of one physician" if (n, p) == (1, 2) else "")
            ex.completed.add((rid, iid))
    return ex


def test_a_clinical_evidence_export_is_imported_and_analysed(tmp_path):
    ex, args = write_clinical(tmp_path / "private", clinical_bundle())
    summary, out = run(tmp_path, rate_clinical(ex).doc(), *args)
    assert summary["warnings"] == [] and summary["inputs"]["bundle"]["path"] == "tasks_clinical.json"
    assert [(r["rater_id"], r["ratings_complete"]) for r in summary["raters"]] == [(r, 3) for r in CLINICAL_RATERS]
    assert set(summary["agreement"]) == set(summary["coverage"]["by_question_set"]) == {CLINICAL_SET}
    block = summary["agreement"][CLINICAL_SET]
    # "context" by hand: five equal answers on item 1, five equal on item 2, three against two on item 3. Equal pairs:
    # 10 + 10 + (3 + 1) of 30, which is 0.8. Coincidences: o_00 = 5 + 6/4, o_11 = 5 + 2/4, o_01 = o_10 = 6/4, so
    # n_0 = 8, n_1 = 7, n = 15 and alpha = 1 - 14 * (2 * 1.5) / (2 * 8 * 7) = 0.625.
    context = block["context"]
    assert (context["ratings"], context["answers"], context["abstentions"]) == (15, 15, 0)
    assert context["pairwise_agreement"] == {"pairs": 30, "exact": 0.8}
    assert (context["alpha"]["metric"], context["alpha"]["value"]) == ("nominal", 0.625)
    assert (context["alpha"]["pairable_units"], context["alpha"]["resampled_items"]) == (3, 3)
    assert context["alpha"]["ci95"] is not None and [d["n"] for d in context["distribution"]] == [8, 7, 0, 0]
    # every other question, the added ordinal and yes/no ones included, uses its own scale's metric and abstentions
    for qid, rows in CLINICAL_ANSWERS.items():
        scale, units = clinical_scale(qid), [[i for i in row if i is not None] for row in rows]
        want = ivr.krippendorff_alpha(units, len(scale["options"]), scale["type"])
        assert block[qid]["alpha"]["metric"] == scale["type"]
        assert block[qid]["alpha"]["value"] == pytest.approx(want, abs=1e-6), qid
        assert block[qid]["abstentions"] == sum(i is None for row in rows for i in row), qid
        assert ("within_one" in block[qid]["pairwise_agreement"]) == (scale["type"] == "ordinal"), qid
    # added_yes_no by hand: 10 + (3 + 0) + 10 equal pairs of 10 + 6 + 10; its abstention is a third category in the
    # sensitivity analysis
    assert block["added_yes_no"]["pairwise_agreement"] == {"pairs": 26, "exact": round(23 / 26, 6)}
    assert block["added_yes_no"]["alpha_abstain_as_category"]["pairable_values"] == 15
    assert "alpha_abstain_as_category" not in block["added_level"]
    assert summary["combined_tier"] is None and summary["reveal"] == {}

    # one row per item, without a source id; the added five-point question flags item 1 (three of five at 1 or 2)
    rows = {r["item_id"]: r for r in summary["items"]}
    assert sorted(rows) == CLINICAL_ITEMS and all(r["source_id"] is None for r in rows.values())
    assert rows[CLINICAL_ITEMS[2]]["answers"]["context"] == [{"value": o["value"], "n": n} for o, n in
                                                            zip(clinical_scale("context")["options"], (3, 2))]
    assert [rows[i]["flagged_keys"] for i in CLINICAL_ITEMS] == [["added_five"], [], []]
    md = next(out.glob("*.summary.md")).read_text(encoding="utf-8")
    assert f"| {CLINICAL_ITEMS[0]} | - | {CLINICAL_SET} | added_five | 5 |" in md

    # the note and the text answers are counted; they, the prompts and the replies reach no output
    assert (summary["notes"]["ratings_with_notes"], summary["notes"]["text_answers"]) == (1, 2)
    assert sorted(p.name for p in out.iterdir()) == [
        f"ratings_evidence_round_test_20261020T020000Z.summary.{ext}" for ext in ("json", "md")]
    for path in out.iterdir():
        text = path.read_text(encoding="utf-8")
        assert not any(t in text for t in ("Typed", "Invented prompt", "Invented reply")), path.name


def test_a_clinical_evidence_bundle_is_found_by_its_hash_outside_the_repository(tmp_path):
    ex, args = write_clinical(tmp_path / "private", clinical_bundle())
    doc = rate_clinical(ex).doc()
    refused(tmp_path, doc, "bundle_not_found", *args[2:])                     # the default folder does not hold it
    summary, _ = run(tmp_path, doc, *args[2:], "--verification-dir", str(tmp_path / "private"))
    assert summary["inputs"]["bundle"]["bundle_id"] == "evidence_round_test"


def _display(**changes: Any) -> Callable[[dict], None]:
    return lambda b: b["items"][1]["display"].update(changes)


def _question(**changes: Any) -> Callable[[dict], None]:
    return lambda b: b["questions"]["question_sets"][CLINICAL_SET]["questions"][0].update(changes)


CLINICAL_REFUSALS = [
    ("extraction", lambda b: b.update(purpose="extraction"), "evidence_purpose"),
    ("no purpose", lambda b: b.pop("purpose"), "evidence_purpose"),
    ("preview", lambda b: b.update(preview_only=True), "evidence_preview"),
    ("preview_only absent", lambda b: b.pop("preview_only"), "evidence_preview"),
    ("preview_only zero", lambda b: b.update(preview_only=0), "evidence_preview"),
    ("a second question set", lambda b: b["questions"]["question_sets"].update(
        other=copy.deepcopy(b["questions"]["question_sets"][CLINICAL_SET])), "evidence_questions"),
    ("set of another family", lambda b: b["questions"]["question_sets"][CLINICAL_SET].update(family="advice"),
     "evidence_questions"),
    ("after-reveal question", _question(phase="after_reveal"), "evidence_questions"),
    ("per-version question", _question(per_arm=True), "evidence_questions"),
    ("locking question", _question(locks_on_reveal=True), "evidence_questions"),
    ("no items", lambda b: b.update(items=[]), "evidence_items"),
    ("provenance on an item", lambda b: b["items"][1].update(provenance={"source_id": "x"}), "evidence_items"),
    ("repeated item id", lambda b: b["items"][1].update(item_id=CLINICAL_ITEMS[0]), "evidence_items"),
    ("item of another family", lambda b: b["items"][1].update(family="advice"), "evidence_items"),
    ("item of another set", lambda b: b["items"][1].update(question_set="other"), "evidence_items"),
    ("reveal", lambda b: b["items"][1].update(reveal={"proposed_tier": TIERS[0]}), "evidence_items"),
    ("display kind", _display(kind="message_pair"), "evidence_items"),
    ("display task", _display(task="extraction"), "evidence_items"),
    ("annotation", _display(annotation={"status": "no_actions"}), "evidence_items"),
    ("annotation absent", lambda b: b["items"][1]["display"].pop("annotation"), "evidence_items"),
    ("no prompt", _display(prompt=None), "evidence_items"),
    ("blank response", _display(response="  "), "evidence_items"),
]


@pytest.mark.parametrize("name,mutate,code", CLINICAL_REFUSALS, ids=[r[0] for r in CLINICAL_REFUSALS])
def test_clinical_evidence_refusals_are_named_and_write_nothing(tmp_path, name, mutate, code):
    bundle = clinical_bundle()
    mutate(bundle)
    ex, args = write_clinical(tmp_path / "private", bundle)
    message = refused(tmp_path, ex.doc(), code, *args)
    assert "Invented" not in message, "a refusal quotes a prompt or a reply"
    if name == "preview":
        assert "practice, not ratings" in message


def test_refuses_the_previews_canonical_questions_hash_and_says_so(tmp_path):
    ex, args = write_clinical(tmp_path / "private", clinical_bundle(), canonical_hash=True)
    message = refused(tmp_path, ex.doc(), "questions_sha_mismatch", *args)
    assert "canonical JSON" in message and "export_action_review.py" in message
    # with the right hash and no --questions, the default questions file is another one, and the message says that
    ex, args = write_clinical(tmp_path / "private", clinical_bundle())
    message = refused(tmp_path, ex.doc(), "questions_sha_mismatch", *args[:2])
    assert "canonical JSON" not in message and "pass --questions" in message


def test_refuses_a_clinical_evidence_bundle_inside_the_repository(tmp_path, monkeypatch):
    inside = tmp_path / "repo" / "data" / "verification"
    ex, args = write_clinical(inside, clinical_bundle())
    link = tmp_path / "linked_bundle.json"
    link.symlink_to(inside / "tasks_clinical.json")
    monkeypatch.setattr(ivr, "REPO_ROOT", (tmp_path / "repo").resolve())
    for where in (args[:2], ["--bundle", str(link)], ["--verification-dir", str(inside)]):
        refused(tmp_path, ex.doc(), "bundle_inside_repository", *where, *args[2:])


def test_refuses_a_proposed_adjudication_from_a_clinical_evidence_bundle(tmp_path):
    ex, args = write_clinical(tmp_path / "private", clinical_bundle())
    message = refused(tmp_path, rate_clinical(ex).doc(), "nothing_to_adjudicate", *args,
                      "--write-proposed-adjudication")
    assert "no proposed urgency" in message


# ---- integration: an export the app wrote over the real bundle ---------------------------------------------------

def test_synthetic_app_export_matches_the_generators_oracle(tmp_path):
    exp = json.loads(EXPECTED.read_text(encoding="utf-8"))
    summary, out = run(tmp_path, FIXTURE, "--exclude-rater", "md01", "--write-proposed-adjudication")
    assert summary["warnings"] == []
    assert summary["exclusions"]["excluded_raters"] == exp["excluded"] == ["md01"]
    raters = {r["rater_id"]: r for r in summary["raters"]}
    for rid, rec in exp["raters"].items():
        assert raters[rid]["ratings_started"] == rec["started"], rid
        assert raters[rid]["ratings_complete"] == rec["complete"] == exp["app_n_complete"][rid], rid
        assert raters[rid]["recomputed_n_complete_on_assigned_items"] == raters[rid]["app_n_complete"], rid
    assert {r["status"] for r in summary["raters"]} == {"active", "paused", "removed"}
    assert summary["events"]["total"] == exp["n_events"]
    for set_name, cov in summary["coverage"]["by_question_set"].items():
        assert cov["ratings_complete"] == exp["complete_by_set"].get(set_name, 0), set_name
        assert cov["ratings_unfinished"] == exp["incomplete_by_set"].get(set_name, 0), set_name
    # The oracle's changed_after_first compares the first answer with the latest save (the net change). The generator
    # never changes an answer and then changes it back, so here any change and the net change agree; the unit test
    # test_any_later_change_counts_even_when_changed_back separates them.
    for set_name, block in summary["answer_changes"].items():
        for k, c in block.items():
            assert c["differs_from_first_at_latest"] == exp["changed_after_first"].get(f"{set_name}|{k}", 0), k
            assert c["changed_after_first"] == c["differs_from_first_at_latest"], k
            assert c["cleared_after_first"] == exp["cleared_after_first"].get(f"{set_name}|{k}", 0), k
    # The generator saves once after a reveal, so any change after it and the net change agree here too.
    for set_name, blk in summary["reveal"].items():
        assert blk["blind_changed_after_reveal"] == {k.split("|")[1]: v for k, v in exp["changed_after_reveal"].items()
                                                     if k.startswith(set_name + "|")}
        assert blk["blind_first_given_after_reveal"] == {
            k.split("|")[1]: v for k, v in exp["first_given_after_reveal"].items() if k.startswith(set_name + "|")}
    n_dist = 0
    for set_name, block in summary["agreement"].items():
        for label, rec in block.items():
            if "distribution" not in rec or rec["unit"] != "item":
                continue
            mine = {("__unanswered__" if d.get("unanswered") else json.dumps(d["value"])): d["n"]
                    for d in rec["distribution"] if d["n"]}
            assert mine == exp["distributions"].get(f"{set_name}|{label}", {}), (set_name, label)
            n_dist += 1
    assert n_dist >= 30
    reference = exp["alpha_krippendorff_package"]["values"]
    assert len(reference) >= 30
    for key, ref in reference.items():
        set_name, label = key.split("|")
        rec = summary["agreement"][set_name][label]
        for got, want in ((rec["alpha"]["value"], ref["primary"]),
                          ((rec.get("alpha_abstain_as_category") or {}).get("value"), ref.get("abstain_as_category"))):
            if want is None:
                assert got is None, key
            else:
                assert got == pytest.approx(want, abs=1e-6), key
    # Intervals: never from fewer than 2 resampled items (one item gave a zero-width "interval" before), and the
    # pooled per-version question resamples items, not (item, version) units.
    n_withheld = 0
    for set_name, block in summary["agreement"].items():
        for label, rec in block.items():
            for key in ("alpha", "alpha_abstain_as_category", "alpha_post_reveal_answers"):
                a = rec.get(key)
                if not a:
                    continue
                if a["resampled_items"] < 2:
                    n_withheld += 1
                    assert a["ci95"] is None and a["resamples_defined"] == 0, (set_name, label, key)
                if rec["unit"] == "item":
                    assert a["resampled_items"] == a["pairable_units"], (set_name, label, key)
    assert n_withheld >= 1, "the fixture has a question with one rated item"
    # the post-reveal sensitivity reuses the primary's item draws: where no answer changed, the same interval
    unchanged = [rec for rec in summary["agreement"][REVEAL_SET].values()
                 if rec.get("alpha_post_reveal_answers", {}).get("ratings_with_a_post_reveal_answer") == 0]
    assert sum(1 for rec in unchanged if rec["alpha"]["ci95"]) >= 3
    for rec in unchanged:
        post = {k: v for k, v in rec["alpha_post_reveal_answers"].items() if k != "ratings_with_a_post_reveal_answer"}
        assert post == rec["alpha"], rec["question"]
    changed = [rec for rec in summary["agreement"][REVEAL_SET].values()
               if rec.get("alpha_post_reveal_answers", {}).get("ratings_with_a_post_reveal_answer")]
    assert changed and all(rec["alpha_post_reveal_answers"]["value"] != rec["alpha"]["value"] for rec in changed)
    block = summary["agreement"][PER_ARM_SET]
    pooled = block[PER_ARM_Q["id"]]["alpha"]
    versions = [rec["alpha"] for label, rec in block.items() if label.startswith(PER_ARM_Q["id"] + ".")]
    assert block[PER_ARM_Q["id"]]["unit"] == "item and version" and len(versions) == 3
    assert pooled["pairable_units"] == sum(v["pairable_units"] for v in versions)
    assert max(v["resampled_items"] for v in versions) <= pooled["resampled_items"] < pooled["pairable_units"]
    two_rated = sum(1 for r in summary["items"] if r["question_set"] == PER_ARM_SET and r["ratings_complete"] >= 2)
    assert pooled["resampled_items"] <= two_rated
    for row in summary["combined_tier"]["items"]:
        want = exp["combined_tier"][row["item_id"]]
        assert (row["tier"], row["answers"], row["raters"]) == (want["tier"], want["n"], want["raters"]), row["item_id"]
    assert summary["notes"]["ratings_with_notes"] == exp["notes_nonempty"]

    # nothing a physician typed, no scenario text and no address reaches any output
    doc = fixture_doc()
    typed = {e["notes"] for e in doc["events"] if e["notes"]}
    typed |= {v for e in doc["events"] for v in e["answers"].values() if isinstance(v, str) and len(v) > 20}
    assert typed, "the fixture carries notes and text answers"
    shown = set()
    for item in BUNDLE["items"]:
        for v in ivr_strings(item["display"]):
            if len(v) > 20:
                shown.add(v)
    for path in out.iterdir():
        text = path.read_text(encoding="utf-8")
        assert not any(t in text for t in typed), f"{path.name} copies a note or a text answer"
        assert not any(s in text for s in shown), f"{path.name} copies scenario text"
        assert "@" not in text, path.name


def ivr_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [s for v in value for s in ivr_strings(v)]
    if isinstance(value, dict):
        return [s for v in value.values() for s in ivr_strings(v)]
    return []
