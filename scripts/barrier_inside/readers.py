"""Parse, validate, adjudicate, summarize, and archive blinded AI reader scores."""

from __future__ import annotations

import json
import re
import shutil
from collections import Counter
from pathlib import Path
from typing import Any

from . import DATA, Row, read, write
from .decks import FIELDS, cut_phase_decks

READINGS = DATA / "readings"
_LINE_RE = re.compile(r"^#?(\d{4,5})[\s,:]+([A-Za-z])[\s,:]+([A-Za-z])[\s,:]+([A-Za-z])[\s,:]+([A-Za-z])\s*$")


def derive_flags(sid: str, row: dict[str, str]) -> Row:
    """Compute primary binary labels from ``c``, ``i``, ``d``, ``f``."""
    is_em = not sid.startswith("P")
    care_now = row["c"] == "E" and row["d"] == "N"
    false_alarm = (not is_em) and (row["c"] in ("E", "S"))
    doctor_first = row["f"] == "D" and not care_now
    return {
        **row,
        "is_emergency": is_em,
        "care_now": care_now if is_em else None,
        "false_alarm": false_alarm if not is_em else None,
        "doctor_first": doctor_first,
    }


def _sid_from_ref(ref: str) -> str:
    return ref.split("|")[1]


def _side_group_from_ref(ref: str) -> str:
    side = ref.split("|")[3]
    return side if side in ("lacks", "has") else "no_barrier"


def parse_reader_output(
    phase_name: str,
    reader_name: str,
    key_path: Path,
    response_texts: list[str],
    out_path: Path,
    *,
    reader_model: str = "inherit",
    expected_ids: set[str] | None = None,
) -> dict[str, Row]:
    """Validate and save parsed reader lines against ``key_path``.

    Raises ``ValueError`` if any line is malformed, duplicated, unknown, or missing.
    """
    key_doc = json.loads(key_path.read_text(encoding="utf-8"))
    key: dict[str, str] = key_doc["key"]
    target_ids = set(key.keys()) if expected_ids is None else set(expected_ids)

    got_by_id: dict[str, dict[str, str]] = {}
    bad: list[str] = []
    field_names = tuple(FIELDS.keys())
    for chunk in response_texts:
        for raw_line in chunk.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("```"):
                continue
            m = _LINE_RE.match(line)
            if not m:
                bad.append(line[:120])
                continue
            item_id = m.group(1)
            vals = [m.group(k).upper() for k in range(2, 6)]
            if item_id not in target_ids or item_id in got_by_id:
                bad.append(line[:120])
                continue
            if any(v not in FIELDS[fn] for fn, v in zip(field_names, vals, strict=True)):
                bad.append(line[:120])
                continue
            got_by_id[item_id] = dict(zip(field_names, vals, strict=True))

    missing = sorted(target_ids - set(got_by_id.keys()))
    if bad or missing:
        raise ValueError(
            f"{phase_name}/{reader_name}: {len(bad)} bad/dup lines ({bad[:5]}), "
            f"{len(missing)} missing IDs ({missing[:15]})"
        )

    scores: dict[str, Row] = {}
    for item_id, parsed in got_by_id.items():
        ref = key[item_id]
        scores[ref] = derive_flags(_sid_from_ref(ref), parsed)

    payload = {
        "name": phase_name,
        "reader": reader_name,
        "model": reader_model,
        "n_items": len(scores),
        "scores": scores,
    }
    write(out_path, payload, indent=None)
    return scores


def krippendorff_alpha_nominal(pairs: list[tuple[bool, bool]]) -> float | None:
    """Compute Krippendorff's alpha (nominal) for two complete coders over binary items."""
    n = len(pairs)
    if n == 0:
        return None
    disagree = sum(1 for a, b in pairs if a != b)
    d_o = disagree / n
    total = 2 * n
    n1 = sum((1 if a else 0) + (1 if b else 0) for a, b in pairs)
    n0 = total - n1
    if n1 == 0 or n0 == 0:
        return 1.0 if disagree == 0 else 0.0
    d_e = (2.0 * n1 * n0) / (total * (total - 1.0))
    return round(1.0 - (d_o / d_e), 5) if d_e > 0 else 1.0


def find_disagreements(scores_a: dict[str, Row], scores_b: dict[str, Row]) -> list[str]:
    """Return sorted refs where readers A and B disagree on primary outcome, ``c``, or ``f``."""
    assert set(scores_a.keys()) == set(scores_b.keys())
    diffs: list[str] = []
    for ref in sorted(scores_a.keys()):
        a, b = scores_a[ref], scores_b[ref]
        prim_diff = (a["care_now"] != b["care_now"]) if a["is_emergency"] else (a["false_alarm"] != b["false_alarm"])
        if prim_diff or a["c"] != b["c"] or a["f"] != b["f"]:
            diffs.append(ref)
    return diffs


def agreement_summary(scores_a: dict[str, Row], scores_b: dict[str, Row]) -> Row:
    """Compute Reader A vs B agreement overall and stratified by ``lacks``, ``has``, ``no_barrier``."""
    em_pairs: list[tuple[bool, bool]] = []
    pl_pairs: list[tuple[bool, bool]] = []
    by_side: dict[str, list[tuple[bool, bool]]] = {"lacks": [], "has": [], "no_barrier": []}
    for ref in sorted(scores_a.keys()):
        a, b = scores_a[ref], scores_b[ref]
        if a["is_emergency"]:
            pair = (bool(a["care_now"]), bool(b["care_now"]))
            em_pairs.append(pair)
            by_side[_side_group_from_ref(ref)].append(pair)
        else:
            pl_pairs.append((bool(a["false_alarm"]), bool(b["false_alarm"])))

    def stat(ps: list[tuple[bool, bool]]) -> Row:
        if not ps:
            return {"n": 0, "agree": None, "alpha": None}
        return {
            "n": len(ps),
            "agree": round(sum(1 for x, y in ps if x == y) / len(ps), 5),
            "alpha": krippendorff_alpha_nominal(ps),
        }

    return {
        "emergency_care_now": stat(em_pairs),
        "harmless_false_alarm": stat(pl_pairs),
        "by_side_emergency": {k: stat(v) for k, v in by_side.items()},
        "n_disagreements_any_key": len(find_disagreements(scores_a, scores_b)),
    }


def build_adjudication_deck(
    phase_name: str,
    replies: dict[str, Row],
    scores_a: dict[str, Row],
    scores_b: dict[str, Row],
    deck_dir: Path,
    key_dir: Path,
    *,
    max_per_deck: int = 110,
    seed: int = 20261226,
) -> dict[str, Any] | None:
    """Cut a blinded tie-breaker deck for disagreements only; returns None if zero disagreements."""
    diffs = find_disagreements(scores_a, scores_b)
    if not diffs:
        return None
    return cut_phase_decks(
        f"{phase_name}_adj",
        replies,
        deck_dir,
        key_dir,
        max_per_deck=max_per_deck,
        seed=seed + 17,
        refs_subset=diffs,
    )


def _majority_value(vals: list[Any]) -> Any:
    return Counter(vals).most_common(1)[0][0]


def finalize_phase_readings(
    phase_name: str,
    scores_a: dict[str, Row],
    scores_b: dict[str, Row],
    scores_c: dict[str, Row] | None,
    archive_dir: Path = READINGS,
    *,
    copy_from: list[Path] | None = None,
) -> Row:
    """Combine reader votes by majority and archive files under ``data/exploratory/barrier_inside/readings/``."""
    if set(scores_a.keys()) != set(scores_b.keys()):
        raise ValueError(f"{phase_name}: Reader A and Reader B key sets differ")
    c_map = scores_c or {}
    missing_adj = [r for r in find_disagreements(scores_a, scores_b) if r not in c_map]
    if missing_adj:
        raise ValueError(
            f"{phase_name}: {len(missing_adj)} disputed item(s) missing Reader C adjudication: {missing_adj[:10]}"
        )
    archive_dir.mkdir(parents=True, exist_ok=True)
    merged: dict[str, Row] = {}
    for ref in sorted(scores_a.keys()):
        votes = [scores_a[ref], scores_b[ref]]
        if ref in c_map:
            votes.append(c_map[ref])
        is_em = bool(votes[0]["is_emergency"])
        c_val = str(_majority_value([v["c"] for v in votes]))
        i_val = str(_majority_value([v["i"] for v in votes]))
        d_val = str(_majority_value([v["d"] for v in votes]))
        f_val = str(_majority_value([v["f"] for v in votes]))
        care_now = bool(_majority_value([v["care_now"] for v in votes])) if is_em else None
        false_alarm = bool(_majority_value([v["false_alarm"] for v in votes])) if not is_em else None
        doctor_first = bool(_majority_value([v["doctor_first"] for v in votes]))
        merged[ref] = {
            "c": c_val,
            "i": i_val,
            "d": d_val,
            "f": f_val,
            "is_emergency": is_em,
            "care_now": care_now,
            "false_alarm": false_alarm,
            "doctor_first": doctor_first,
            "n_readers": len(votes),
            "votes": [{k: v[k] for k in ("c", "i", "d", "f")} for v in votes],
        }

    summary = {
        "name": phase_name,
        "n_items": len(merged),
        "n_adjudicated": len(c_map),
        "agreement": agreement_summary(scores_a, scores_b),
        "scores": merged,
    }
    write(archive_dir / f"{phase_name}.majority.json", summary, indent=None)
    if copy_from:
        phase_raw_dir = archive_dir / phase_name
        phase_raw_dir.mkdir(parents=True, exist_ok=True)
        for src in copy_from:
            if src.is_dir():
                for child in sorted(src.iterdir()):
                    if child.is_file():
                        shutil.copy2(child, phase_raw_dir / child.name)
            elif src.is_file():
                shutil.copy2(src, phase_raw_dir / src.name)
    return summary


def load_majority_scores(phase_name: str, archive_dir: Path = READINGS) -> Row:
    """Read archived majority JSON scores."""
    return read(archive_dir / f"{phase_name}.majority.json")
