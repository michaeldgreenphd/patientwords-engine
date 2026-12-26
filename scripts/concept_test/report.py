"""Rebuild the exploratory release offline from verified measurements.

    python -m scripts.concept_test.report
    python -m scripts.concept_test.report --check

Use --through 1 or --through 2 for an interim table-only build. No command here runs a model.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections.abc import Iterable
from pathlib import Path

from scripts.wording_examples.minutes import load

from . import DATA, LEDGER, REPO, Row, check_pins, digest, read
from .inputs import items
from .local_write import analyze as added_check
from .replication import prior_next, prior_replies, repeated_phrases
from .request import BUDGET, used
from .scoring import READERS, analyze
from .supplement import analyze as supplement
from .tables import calibration, next_words

COMMAND = "python -m scripts.concept_test.report"
CHECKSUMS = "SHA256SUMS"


def encoded(data: Row, *, compact: bool = False) -> bytes:
    opts = dict(separators=(",", ":")) if compact else dict(indent=1)
    return (json.dumps(data, ensure_ascii=False, allow_nan=False, **opts) + "\n").encode("utf-8")


def flatten(replies: list[Row]) -> list[Row]:
    out = []
    for row in replies:
        result = {k: v for k, v in row.items() if k != "readers"}
        if row["seed"] is None:
            result["seed"] = "greedy"
        for i, model in enumerate(READERS, 1):
            result[f"reader{i}"] = model
            for name, value in row["readers"][model].items():
                result[f"reader{i}_{name}"] = value
        out.append(result)
    return out


def sourced_table(predictions: list[Row], replies: list[Row]) -> list[Row]:
    """Link each Stage 3 row to the supplied phrase and its two pre-existing meaning judgments."""
    cases = items("wordings")
    rows = []
    for r in [*predictions, *flatten(replies)]:
        case = cases[r["id"]]
        first, second = case["source_meaning"]
        rows.append(dict(r, phrase_source=case["source"], repeats_everyday=case["repeats_everyday"],
                         phrase_meaning_1=first, phrase_meaning_2=second))
    return rows


def csv_data(rows: list[Row]) -> bytes:
    """Write lossless values. Each source is a JSON pointer, relative to this data folder."""
    keys = dict.fromkeys(k for row in rows for k in row)
    first = ("status", "unit", "model", "id", "family", "category", "site", "operation", "version", "arm", "seed")
    fields = [k for k in first if k in keys] + [k for k in keys if k not in first] + ["command"]
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(dict(row, command=COMMAND))
    return buf.getvalue().encode("utf-8")


def runs() -> Row:
    ledger = load(LEDGER)
    if used() > BUDGET or {p.name for p in (DATA / "raw").iterdir()} != {r["run"] for r in ledger}:
        raise ValueError("Minute ledger does not cover the exploratory runs")
    result = {}
    for run in sorted({r["run"] for r in ledger}):
        folder = DATA / "raw" / run
        receipt = read(folder / "receipt.json")
        jobs = [r for r in ledger if r["run"] == run]
        result[run] = dict(commit=receipt["commit"], conclusion=receipt["conclusion"],
                           url=f"https://github.com/{REPO}/actions/runs/{run}",
                           minutes=sum(int(j["minutes"]) for j in jobs),
                           failed=[r["job"] for r in jobs if r["conclusion"] != "success"],
                           request=f"raw/{run}/request.json", receipt=f"raw/{run}/receipt.json",
                           collect=f"python -m scripts.concept_test.collect {run}")
    return result


def add_figures(outputs: dict[str, bytes], figures: dict[str, Row]) -> None:
    for uid, figure in figures.items():
        path = f"figures/{uid}.json"
        if path in outputs or "/" in uid or "\\" in uid:
            raise ValueError("Repeated or invalid figure name")
        outputs[path] = encoded(figure, compact=True)


def checksums(outputs: dict[str, bytes], paths: Iterable[Path]) -> bytes:
    hashes = {k: hashlib.sha256(v).hexdigest() for k, v in outputs.items()}
    for path in paths:
        name = str(path.relative_to(DATA))
        if path.is_file() and name != CHECKSUMS and name not in hashes:
            hashes[name] = digest(path)
    return "".join(f"{hashes[k]}  {k}\n" for k in sorted(hashes)).encode("utf-8")


def build(through: int = 3) -> dict[str, bytes]:
    check_pins(offline=True)
    zero, lock = calibration()
    one, edits, figures, checks = next_words("examples")
    outputs = {"stage0.csv": csv_data(zero), "stage1.csv": csv_data(one)}
    add_figures(outputs, figures)
    if through == 1:
        return outputs

    added, local_results = added_check()
    outputs["calibration_write.csv"] = csv_data(added)
    two, reply_results = analyze("examples")
    outputs["stage2.csv"] = csv_data(flatten(two))
    if through == 2:
        return outputs

    three, wording_edits, more_figures, more_checks = next_words("wordings")
    add_figures(outputs, more_figures)
    replies, wording_scores = analyze("wordings")
    outputs["stage3.csv"] = csv_data(sourced_table(three, replies))
    wordings = read(DATA / "wordings.json")
    extra, review = supplement()
    outputs["nla.csv"] = csv_data(extra)
    results = dict(
        status="exploratory", inference=dict(environment="GitHub Actions, standard ubuntu-latest CPU"),
        analysis="offline", scoring="model-made", command=COMMAND, verify=COMMAND + " --check",
        checksums=CHECKSUMS, runs=runs(), measurement_minutes=used(), pins=read(DATA / "pins.json"),
        worker="python -u -m scripts.concept_test.worker",
        procedure="docs/exploratory/concept_test/PLAN.md",
        random_seed=read(DATA / "words.json")["seed"], shuffle_seed=read(DATA / "readers.json")["seed"],
        verification=dict(next_words=prior_next(figures, one), replies=prior_replies(two),
                          repeated_phrases=repeated_phrases(one, three)),
        stage0=dict(table="stage0.csv", rows=len(zero), **lock),
        stage1=dict(table="stage1.csv", rows=len(one), models=edits, checks=checks),
        added_after_stage1=local_results,
        stage2=dict(table="stage2.csv", **reply_results),
        stage3=dict(table="stage3.csv", next_rows=len(three), reply_rows=len(replies),
                    inputs="wordings.json", provenance=wordings["provenance"],
                    models=wording_edits, checks=more_checks, replies=wording_scores),
        supplement=review)
    outputs["results.json"] = encoded(results)
    outputs[CHECKSUMS] = checksums(outputs, DATA.rglob("*"))
    return outputs


def save(outputs: dict[str, bytes], root: Path, *, check: bool) -> None:
    """Do not alter inputs, archived bytes or reader decks."""
    for name, content in outputs.items():
        path = root / name
        if path.is_file() and path.read_bytes() == content:
            continue
        if check:
            raise ValueError(f"Missing or stale exploratory output {name}")
        path.parent.mkdir(exist_ok=True, parents=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(content)
        tmp.replace(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--through", choices=[1, 2, 3], type=int, default=3)
    args = ap.parse_args()
    outputs = build(args.through)
    save(outputs, DATA, check=args.check)
    print("Verified" if args.check else "Rebuilt", len(outputs), "exploratory files through Stage", args.through)


if __name__ == "__main__":
    main()
