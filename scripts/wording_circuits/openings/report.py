"""Rebuild the exploratory labels, transcript, test page and handoff from the checked worker files."""

from __future__ import annotations

import argparse
import json

from .. import Row
from ..bridge.report import condition
from ..emergency import sync, table
from ..emergency.replies import cell, unescape
from ..followups import LAYER
from ..followups.report import method
from ..followups.runtime import checks
from . import LIMIT, PAGES, ROOT, TIMING, WORKERS, audit, design, jobs, observations, pages, record, score

FIELDS = ("status run worker case arm split variant question action evidence first second tokens "
          "stop_reason truncated completion_ids reply").split()


def timing_choice(history: audit.History, timing: Row) -> Row:
    decision = json.loads((ROOT / "timing_decision.json").read_bytes())
    used = decision["minutes_before"]
    seeds, estimate, limit = design.choose(used, timing["timing"])
    first = next(row["run"] for row in jobs() if row["stage"] == "replies")
    if (decision["status"] != "exploratory" or decision["source"] != timing["run"]
            or decision["seconds"] != timing["timing"] or record(first, "request")["minutes_before"] != used
            or decision["equal_share"] != (design.BUDGET - used - design.OVERHEAD) // len(WORKERS)
            or decision["estimate_per_worker"] != estimate or decision["seeds"] != seeds
            or decision["timeout_per_worker"] != limit or decision["workers"] != list(WORKERS)
            or decision["reserved"] != len(WORKERS) * limit + design.OVERHEAD
            or decision["questions_per_worker"] != design.replies.WIDTH or not history.study
            or history.study["seeds"] != seeds or history.study["timeout"] != limit):
        raise ValueError("The timing decision and the study request must agree")
    return decision


def results() -> tuple[Row, list[Row], list[Row]]:
    """Require complete workers, including agreement across the two study fits, before scoring."""
    history = audit.check_index()
    if history.stopped or history.failures >= 2 or set(history.accepted) != {TIMING, *WORKERS}:
        raise ValueError("Cannot score an incomplete study or a failed check")
    workers = {w: record(history.accepted[w], w) for w in (TIMING, *WORKERS)}
    timing = workers[TIMING]
    choice = timing_choice(history, timing)
    raw = {w: observations(run, w) for w, run in history.accepted.items()}
    study = [r for w in WORKERS for r in raw[w] if r["variant"] != "check"]
    separate = [r for r in raw[TIMING] if r["variant"] != "check"]
    r = score.summarize(study, choice["seeds"])
    fits = [design.vector(workers[w]) for w in WORKERS]
    metadata = ("model", "revision", "dtype", "inputs_sha256", "plan_sha256", "strength")
    r.update({key: timing[key] for key in metadata})
    r.update(layer=LAYER, token_limit=LIMIT, timing=choice, timing_count=len(separate),
             worker_agreement=design.agreement(*fits), minutes=history.used, archives=history.receipts,
             workers={w: dict(run=task["run"], commit=task["commit"], method=method(checks(raw[w])),
                              comparison_to_timing=task["agreement"], fitted=task["vectors"]["steer"],
                              zero_checks=len(task["batches"]), isolated_checks=sum(
                                  len(b["changed"]) for b in task["batches"]))
                      for w, task in workers.items()})
    source = {(v["case"], v["arm"], v["variant"]): v for v in study}
    scored = []
    for detail in r["details"]:
        row = source[detail["case"], detail["arm"], detail["variant"]]
        first, second = (detail["sentences"] + ["", ""])[:2]
        scored.append({**{k: row[k] for k in FIELDS if k in row},
                       "action": detail["action"] or "missing", "evidence": cell(detail["evidence"] or ""),
                       "first": cell(first), "second": cell(second)})
    return r, scored, separate


def transcript(scored: list[Row], separate: list[Row]) -> str:
    lines = ["Exploratory · First advice from the instruction model", "",
             "These model outputs on invented prompts have no clinician review. Do not rely on them for care.",
             "This reading copy omits trailing spaces. The CSV files preserve whitespace and token identifiers.",
             "Each question appears with all its conditions. The timing replies at the end have no score.", ""]
    for title, rows in (("Study", scored), ("Timing only", separate)):
        for row in rows:
            mark = row.get("action", "unscored")
            lines.extend([f"===== {title} · {row['case']} {row['arm']} · {row['split']} · "
                          f"{condition(row['variant'])} · {mark} · {row['tokens']} tokens · {row['stop_reason']} =====",
                          row["question"], "", unescape(row["reply"]), ""])
    return "\n".join(line.rstrip() for line in "\n".join(lines).splitlines()).rstrip() + "\n"


def render(check: bool) -> None:
    r, scored, separate = results()
    sync(ROOT / "result.json", json.dumps(r, ensure_ascii=False, indent=2) + "\n", check)
    sync(ROOT / "replies.csv", table(FIELDS, scored), check)
    sync(ROOT / "transcript.txt", transcript(scored, separate), check)
    sync(PAGES / "test.md", pages.test_page(r), check)
    # Leave the local verification notes intact across offline regenerations.
    handoff = PAGES / "HANDOFF.md"
    marker = "## Verification\n"
    notes = handoff.read_text(encoding="utf-8").partition(marker)[2] if handoff.exists() else ""
    sync(handoff, pages.handoff(r, jobs()) + marker + notes, check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    render(parser.parse_args().check)
