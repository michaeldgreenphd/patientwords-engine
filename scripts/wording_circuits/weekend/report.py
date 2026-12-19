"""Rebuild the exploratory results, labels, short pages and handoff from the checked worker files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .. import Row
from ..emergency import digest, sync
from ..followups import runtime as previous
from ..followups.report import method
from . import PAGES, ROOT, RULE, STAGES, STATUS, audit, barrier_page, barriers, design, dose, dose_page, jobs, pages, plot, push, push_page, raw, record, scoring, validate

HANDOFF = PAGES / "HANDOFF.md"
SEPARATOR = "## Verification\n"


def dump(body: Row) -> str:
    return json.dumps(body, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def source(h: audit.History, stage: str) -> Row:
    workers = []
    for label in sorted(h.workers(stage)):
        run = h.accepted[label]
        worker = record(run, label)
        terms = previous.checks(raw(run, label))
        batches = worker["batches"]
        workers.append(dict(label=label, run=run, commit=worker["commit"], model=worker["model"],
                            revision=worker["revision"], dtype=worker["dtype"], method=method(terms),
                            agreement=worker["agreement"], reference=worker["reference"],
                            zero=max(b["zero"] for b in batches), batches=len(batches),
                            raw_sha256=digest(STATUS / f"{run}-{label}.csv"),
                            record_sha256=digest(STATUS / f"{run}-{label}.json")))
    return dict(status="exploratory", stage=stage, plan_sha256=design.PLANS[stage], rule_sha256=RULE,
                window_sha256=None if stage == "a" else digest(ROOT / "window.json"),
                manifest_sha256=design.fingerprint(design.manifest(stage)), workers=workers,
                jobs=[r for r in jobs() if r["stage"] == stage], archives=[a for a in h.receipts if a["stage"] == stage])


def written(text: str) -> str:
    """Use the original reply fields for exact whitespace. Keep Markdown free of trailing spaces."""
    return "\n".join(line.rstrip() for line in text.splitlines()).strip() + "\n"


def stopped_replication(h: audit.History, files: dict[Path, str]) -> Row:
    """A failed control answers the method question only. Never score the calibration rows as replies."""
    result = source(h, "e")
    (receipt,) = result["archives"]
    run, label = receipt["run"], receipt["label"]
    worker = record(run, label)
    data = raw(run, label)
    terms = validate.term_rows(record(run, "request"), worker, data)
    if (worker["method_passed"] is not False or h.workers("e") or (ROOT / "labels_e.csv").exists()
            or receipt["rows"] != len(terms)):
        raise ValueError("The failed replication check cannot have reply labels")
    result["workers"] = [dict(label=label, run=run, commit=worker["commit"], model=worker["model"],
                              revision=worker["revision"], dtype=worker["dtype"], method=method(terms),
                              agreement=None, reference=None, zero=None, batches=0,
                              raw_sha256=digest(STATUS / f"{run}-{label}.csv"),
                              record_sha256=digest(STATUS / f"{run}-{label}.json"))]
    result.update(decision="failed", method_passed=False, reason="D15 term check", replies=0, questions=0,
                  planned_questions=sum(len(b.items) for b in design.manifest("e")[label]),
                  check_rows=len(terms), checks=terms, load_seconds=worker["load_seconds"],
                  window_applied=False, greedy=None, samples=None, barrier_decision="undecided")
    files[ROOT / "result_e.json"] = dump(result)
    files[PAGES / "test_e.md"] = written(barrier_page.stop_page(result))
    return result


def outputs(h: audit.History, stage: str, files: dict[Path, str], results: dict[str, Row]) -> Row:
    if stage == "e" and stage in h.stopped:
        return stopped_replication(h, files)
    rows = h.rows(stage)
    if stage == "a":
        result, labels = scoring.screen(rows)
        files[ROOT / "window.json"] = dump(result["choice"])
        page = pages.screen_page(result)
    elif stage == "b":
        result, labels = push.result(rows, h.rows("a"))
        page = push_page.page(result)
    elif stage == "c":
        result, labels = dose.result(rows, h.rows("b"))
        files[ROOT / "figures" / "dose.svg"] = plot.chart(result)
        page = dose_page.page(dict(result, replies=len(rows)))
    elif stage in ("d", "e"):
        result, labels = barriers.result(rows, extra=stage == "e")
        result["token_checks"] = {k: record(h.accepted[k], k)["length_check"] for k in sorted(h.workers(stage))}
        if stage == "d":
            files[ROOT / "figures" / "barriers.svg"] = plot.barriers(result["samples"], barrier_page.NAMES)
        readings = dict(result, replies=len(rows), workers=source(h, stage)["workers"])
        page = (barrier_page.extra_page(readings, results["d"]) if stage == "e"
                else barrier_page.page(readings))
    else:
        raise ValueError("Unknown completed stage")
    body = dict(**source(h, stage), replies=len(rows), **result)
    files[ROOT / f"result_{stage}.json"] = dump(body)
    files[ROOT / f"labels_{stage}.csv"] = scoring.scores(labels)
    files[PAGES / f"test_{stage}.md"] = written(page)
    return body


def handoff(results: dict[str, Row], h: audit.History, files: dict[Path, str]) -> str:
    screen = results["a"]
    summary = [f"- **[A · Reading window](test_a.md)** {pages.screen_line(screen)}"]
    sections = ["## Which window did we keep?", pages.window_text(screen),
                "## How did the rules label each unchanged reply?", pages.screen_table(screen)]
    if "b" in results:
        b = results["b"]
        summary.append(f"- **[B · Fitted push](test_b.md)** {push_page.line(b)}")
        sections.extend(["## How did the push change the greedy labels?", push_page.greedy(b),
                         "### Did the clinical references lose matches?", push_page.clinical(b),
                         "## What happened across repeated draws?", push_page.comparisons(b),
                         "### How often did each question match?", push_page.samples(b)])
    if "c" in results:
        c = results["c"]
        summary.append(f"- **[C · Strength and site](test_c.md)** {dose_page.line(c)}")
        sections.extend(["## What did each strength do?", dose_page.strength_table(c),
                         "### Did the earlier, wider edit help?", dose_page.site_table(c)])
    if "d" in results:
        d = results["d"]
        summary.append(f"- **[D · Barriers](test_d.md)** {barrier_page.line(d)}")
        sections.extend(["## What changed with barriers in sampled replies?", barrier_page.summary(d),
                         "### How often did the sampled replies name an emergency action?",
                         barrier_page.action_counts(files[ROOT / "labels_d.csv"]),
                         "### Which sampled replies mentioned access?", barrier_page.access(d),
                         "### What did greedy replies show?", barrier_page.table(d["greedy"]),
                         "### Which greedy replies mentioned access?", barrier_page.mentions(d["greedy"])])
    if "e" in results:
        e = results["e"]
        stopped = e.get("method_passed") is False
        line = barrier_page.stop_line(e) if stopped else barrier_page.line(e)
        summary.append(f"- **[E · Second model](test_e.md)** {line}")
        detail = barrier_page.stop_details(e) if stopped else barrier_page.replication(e, results["d"])
        sections.extend(["## What happened on the second model?", detail])
    quotes = ["## What did the model actually write?", "### Both unchanged S4 replies",
              "The split names the S4 reference clinical. It has no S4 O1.", pages.screen_quotes(screen)]
    if "d" in results:
        quotes.extend(["### The ten planned greedy windows from D", barrier_page.QUOTED_LIMIT,
                       barrier_page.quotes(results["d"])])
    todo = ", ".join(k.upper() for k in STAGES if k not in results)
    notes = HANDOFF.read_text(encoding="utf-8").partition(SEPARATOR)[2].strip() if HANDOFF.exists() else ""
    pending = "Stage E has yet to be reported." if todo == "E" else f"Stages {todo} have yet to be reported."
    status = pending if todo else "All five stages are accounted for."
    if results.get("e", {}).get("method_passed") is False:
        status = ("A through D finished on one small instruction model, Gemma-2-2B-it, on CPU in bfloat16. "
                  "The required check stopped E before any Qwen replies. The barrier results cover eight invented "
                  "situations. They cannot establish how other models or people would respond. "
                  "A useful next check would compare these labels with an independent reading of the actual first "
                  "actions, including the cases where the rule missed an action or mistook attention for money.")
    return written("\n\n".join([
        "# Wording and the first advice · Exploratory handoff", "\n".join(summary), pages.LIMITS,
        "[Window and labels](#which-window-did-we-keep) · [Sampling](#what-happened-across-repeated-draws) · "
        "[Strength and site](#what-did-each-strength-do) · "
        "[Barriers](#what-changed-with-barriers-in-sampled-replies) · "
        "[Second model](#what-happened-on-the-second-model) · "
        "[Quotations](#what-did-the-model-actually-write) · [Jobs and archives](#what-did-each-job-use) · "
        "[Verification](#verification)",
        *sections, *quotes, "## What did each job use?", pages.ledger(jobs(), h.receipts),
        "### Did the checks pass before each measurement?", pages.checks(results),
        "## What remains?", status, SEPARATOR.rstrip(), notes or "The full offline checks are in progress.",
    ]))


def render(*, check: bool, strict: bool = True) -> None:
    h = audit.history(strict=strict)
    done = {j["stage"] for j in jobs()}
    if not done or set(STAGES[:len(done)]) != done:
        raise ValueError("Missing earlier stage")
    files: dict[Path, str] = {}
    results: dict[str, Row] = {}
    for s in STAGES:
        if s in done:
            results[s] = outputs(h, s, files, results)
    files[HANDOFF] = handoff(results, h, files)
    for path, text in files.items():
        sync(path, text, check)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    render(check=args.check)
    print("Exploratory result files, labels, pages and handoff", "verified" if args.check else "generated")


if __name__ == "__main__":
    main()
