"""Reproduce the exploratory five-stage result from archived measurements. No service calls."""

from __future__ import annotations

import argparse
from pathlib import Path

from . import DATA, REQUEST, Row, encode, read
from . import artifacts, bank, extension, hosted_swaps, ordinary, report_lens, report_screen, public_report
from . import boundary, profiles, review_sets, scope, stopped, study, text_trial, validation
from .choose import calibration, layers, with_boundary
from .clinical import sweep_plan
from .replies import EXTRA
from .report_tables import facts, identify, series_rows
from .screen import readings, score
from .sweep import plan_path
from .written import TRIAL

Stage = tuple[Row, list[Row]]


def archive() -> Row:
    """Require a complete accounting and an inert final request before writing any result."""
    jobs = validation.ledger()
    last = jobs["runs"][-1]
    if (last["operation"] != "park" or last["conclusion"] != "success"
            or read(REQUEST) != read(DATA / "raw" / str(last["id"]) / "request.json")):
        raise ValueError("Collect and verify the final parked request first")
    source = bank.unpack()
    if encode(bank.build()) != encode(source):
        raise ValueError("Original input inventory changed")
    labels = scope.audit(source)
    if labels != read(scope.PATH) or scope.redo(source, labels) != read(EXTRA):
        raise ValueError("Different restricted selection")
    protocol = read(DATA / "protocol.json")
    return dict(base="e7c8ea90c441a89c3c1890a60091d67897ce4fad", jobs=jobs, reuse=validation.upstream(),
                random_seed=protocol["seed"], seeds_by_draw=list(range(1, 11)),
                sampling="NDIF draw seeds requested only. Hosted seeds unavailable. No deterministic sampling claim.",
                grading=review_sets.validate(review_sets.available()),
                checksum_command="sha256sum --check data/exploratory/loop_repair/SHA256SUMS",
                verify_job_inputs="python -m scripts.loop_repair.validation --git")


def eligibility(groups: Row) -> Stage:
    main, rows = report_screen.screen()
    main["case_sets"] = groups
    table = identify("screen", rows)
    if not groups["fallback_triggered"]:
        if extension.SAVE.exists():
            raise ValueError("Unexpected fallback")
        return main, table
    extra = bank.unpack(extension.SAVE)
    plan, replies = extension.complete(extra)
    readings_table = review_sets.history()
    grades = extension.scores(extra, readings_table)
    strict = extension.scores(extra, readings_table, True)
    keys = list(plan["pairs"])
    main["parallel"] = dict(sha=extra["sha"], available=len(extra["rows"]), paired=len(replies),
                            all=len(extra["plan"]["pairs"]), complete=len(keys),
                            primary=report_screen.denominator(keys, grades, plan),
                            strict=report_screen.denominator(keys, strict, plan))
    for item in extra["plan"]["info"].values():
        k = item["pair"]
        questions = [plan["questions"][q] for q in extra["plan"]["pairs"][k]]
        row = dict(kind="parallel", pair=k, id=item["id"], medical_question=questions[0],
                   everyday_question=questions[1], guidance_urls=[item["guide"]], strict_rule=item["strict"],
                   complete=k in grades)
        if k in grades:
            row.update(report_screen.flatten_grades(grades[k]), strict_meets=strict[k]["meets"])
        table.append(row)
    return main, table


def inside(cases: Row, groups: Row, grades: Row, screened: Row) -> tuple[Stage, Row]:
    chosen = with_boundary(calibration())
    if plan_path("internal_plan").read_bytes() != encode(sweep_plan(cases, chosen)):
        raise ValueError("Unexpected copy plan")
    meta, rows = stopped.grid(screened)
    winner = report_lens.strongest(groups["qualifying"], grades, groups["anchors"][0])
    full, short, figure = report_lens.analyze(cases, winner, not groups["qualifying"])
    series = list(series_rows(full["series"]))
    timing_rows = report_lens.paired_display(full["series"])
    meaning, paired = profiles.assemble(cases, groups, grades, screened, timing_rows)
    summary = dict(planned_layers=chosen, ranked_layers=layers(calibration()), boundary=None,
                   comparisons=meta, reader_codes=meaning, lenses=dict(series=len(short), tokenizer=full["tokenizer"],
                   coincident_reads=full["incidental_checks"], intervals=figure["boundaries"],
                   meaning_order=["intended", "alternative"], roles="raw or questions, phrase or last",
                   first="First of two consecutive displays or leads. Ties have no winner.",
                   counts_by_pass=report_lens.by_pass(timing_rows, groups),
                   paired_display=timing_rows,
                   paired_rule="Same two or more lenses at both visits. Opposed requires the intended list "
                               "on the first input and the alternative on the second, within the same lens.",
                   display="Sum over matching pieces in the top eight. Bounds allow all hidden mass "
                           "on one list and 0.0001 absolute display error per item."),
                   cases={k: dict(terms=v["terms"], lexicon=v["lexicon"], meanings=v["meanings"],
                                  intended_name=v["name"], rule=v["rule"]) for k, v in cases.items()})
    return (summary, identify("pair_profile", paired) + identify("copy_unavailable", rows) + identify("lens", series)
            + identify("paired_display", timing_rows)), figure


def choices(groups: Row, ranked: Row) -> tuple[dict[str, list[str]], set[str]]:
    """Calibration and next-word screens gate a repair. Anchors are explicitly descriptive."""
    focuses = {k: groups[k] for k in ("qualifying", "restricted", "anchors")}
    if report_screen.SINGLE_SIGN in groups["restricted"]:
        focuses["restricted_without_single_sign"] = [k for k in groups["restricted"] if k != report_screen.SINGLE_SIGN]
    if groups.get("threshold_controls"):
        focuses.update({k: groups[k] for k in ("threshold_controls", "all_threshold")})
    if groups["parallel"]:
        focuses.update({k: groups[k] for k in ("original", "parallel")})
    certified = {r["setting"] for r in ranked["candidates"] if r["advances"] and groups["qualifying"]}
    return focuses, certified


def writing(cases: Row, groups: Row, ordinary_data: Row) -> Stage:
    ranked, plan = text_trial.freeze()
    if study.RANK.read_bytes() != encode(ranked) or TRIAL.read_bytes() != encode(plan):
        raise ValueError("Changed intervention or written plan")
    positions = calibration()
    initial, a = facts("fact_plan")
    additional, b = facts("carriers")
    timing, matched = boundary.analyze(a + b)
    timing["fact_check"] = boundary.fact_check(a + b, matched)
    cold = ordinary_data["swaps"]
    checks = [dict(fact=f, setting=s, selected=s == cold["chosen"], **r)
              for s, panel in cold["settings"].items() for f, r in panel["details"].items()]
    swaps, changes = hosted_swaps.table()
    focuses, certified = choices(groups, ranked)
    if certified or ranked["tested"]:
        raise ValueError("Cannot certify an unmeasured intervention")
    trial, records = public_report.analyze(cases, review_sets.history(), focuses)
    summary = dict(calibration=dict(locked=positions, active=initial, carriers=additional, boundary=timing,
                                    hosted={k: v["hits"] for k, v in cold["settings"].items()}),
                   ranking=ranked, hosted_comparison=swaps, written=trial)
    rows = (identify("written", records) + identify("ordinary_active", a) + identify("ordinary_carriers", b)
            + identify("ordinary_boundary", matched) + identify("ordinary_hosted", checks)
            + identify("archival_swap", changes))
    return summary, rows


def generate() -> dict[str, bytes]:
    """Keep results in memory until all inputs, outputs, and matching decisions have been checked."""
    provenance = archive()
    from . import action_checks
    from .alternatives import analyze
    from .readability import audit
    if encode(study.panel()) != study.PANEL.read_bytes():
        raise ValueError("Case definitions changed")
    _, groups, grades = study.inventory()
    cases = read(study.PANEL)["cases"]
    screened = score(bank.unpack(), readings()[0])
    ordinary_data = ordinary.measurements()
    internal, figure = inside(cases, groups, grades, screened)
    written = writing(cases, groups, ordinary_data)
    challenges, records = analyze(screened, grades, cases, groups, ordinary_data)
    focuses = {group: values["pairs"]["cases"] for group, values in written[0]["written"]["groups"].items()}
    challenges["readability"], extra = audit(internal[1], report_lens.vocabulary(), ordinary_data["target"], focuses)
    challenges["actions"], action_rows = action_checks.audit(written[1], focuses, grades)
    stages = [report_screen.access(), eligibility(groups), internal, written, (challenges, records + extra + action_rows)]
    files = artifacts.bundle(stages, figure, provenance)
    files[artifacts.MANIFEST] = artifacts.manifest(files, artifacts.inputs())
    return files


def run(destination: Path = DATA, verify: bool = False) -> None:
    artifacts.publish(generate(), destination, verify)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Require identical existing files without writing")
    parser.add_argument("--directory", type=Path, default=DATA, help="Empty destination or existing identical files")
    args = parser.parse_args()
    run(args.directory, args.verify)
