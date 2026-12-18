"""Exploratory requests use one fresh hosted worker each and a separate 250-minute ledger."""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.logits_eval import resolve_pinned_model

from .. import MODEL, REQUEST, Row, cases, prompts
from ..emergency import COMMON, sync, table
from ..emergency.screen import token_ids
from ..lessons import FROZEN, inputs, steer
from ..lessons.runtime import elapsed, run_hosted
from ..readout import compact
from ..request import OVERHEAD
from ..rules import groups
from ..worker import save
from . import CASES, LAYER, ROOT, SEEDS, existing, midpoint, predict, rebuild, release, stability

BRANCH = "astra/cs221m-followups"
BUDGET = 250
LIMITS = {"stability": 85, "midpoint": 65, "rebuild": 75}
LABELS = "leader_id leader in_group tie mass starts".split()
FIELDS = COMMON + "variant layer position self_error detail".split() + LABELS


def reservations(jobs: list[Row], *, caps: dict[str, int] = LIMITS, budget: int = BUDGET,
                 fit_balance: bool = False) -> dict[str, int]:
    """Count whole limits before admission and rounded job times afterwards."""
    balance = 0
    before = {}
    seen = set()
    for run, block in groups(jobs, "run").items():
        stage = block[0]["stage"]
        if not run.isdigit() or stage not in caps or any(r["stage"] != stage for r in block):
            raise ValueError("Unknown request")
        cap = min(caps[stage], budget - balance - OVERHEAD) if fit_balance else caps[stage]
        limits = dict(plan=5, worker=cap, collect=15)
        if cap < 1 or balance + sum(limits.values()) > budget:
            raise ValueError("Request exceeded the available balance")
        if [j["role"] for j in block] not in (["plan"], list(limits)):
            raise ValueError("Missing or repeated job")
        if len(block) == 1 and block[0]["outcome"] == "success":
            raise ValueError("Missing worker")
        before[run] = balance
        for j in block:
            used = elapsed(j["started"], j["finished"])
            if (j["job"] in seen or not j["job"].isdigit() or int(j["requested"]) != limits[j["role"]]
                    or j["status"] != "exploratory" or int(j["used"]) != used or used < 0):
                raise ValueError("Bad job identity, charge or reservation")
            seen.add(j["job"])
            balance += used
    if balance > budget:
        raise ValueError("Runner-minute cap exceeded")
    return before


def spent() -> int:
    jobs = existing("jobs")
    runs = reservations(jobs)
    if any(p.name.split("-")[0] not in runs for p in (ROOT / "status").glob("*.json")):
        raise ValueError("Account for all previous jobs first")
    return sum(int(j["used"]) for j in jobs)


def authorize(config: Row, now: datetime) -> None:
    if os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("GITHUB_REF_NAME") != BRANCH:
        raise ValueError("Only the first attempt on the follow-up branch is allowed")


def check_inputs() -> None:
    """The term check uses the original token alignment code and the exact frozen text."""
    bank = cases()
    for item in inputs()["witnesses"]:
        if item["id"] in ("D15", "I20"):
            for frame in item["frames"]:
                pair = prompts(bank[item["id"]], frame["frame"])
                if list(frame["prompts"].values())[:2] != list(pair[:2]):
                    raise ValueError("Term check changed since the split")


def work(config: Row) -> list[Row]:
    stage, minutes, used = (config[k] for k in ("stage", "timeout", "minutes_before"))
    if (config.get("study") != ROOT.name or config.get("status") != "exploratory" or stage not in LIMITS
            or config["case_ids"] != list(CASES) or type(minutes) is not int or minutes != LIMITS[stage]):
        raise ValueError("Unknown design, targets or worker limit")
    if type(used) is not int or used != spent() or used + OVERHEAD + minutes > BUDGET:
        raise ValueError("Wrong balance or insufficient runner minutes")
    check_inputs()
    for prior in LIMITS:
        if prior == stage:
            break
        if not existing(prior):
            raise ValueError("Missing preceding test")
    if (ROOT / f"{stage}.csv").exists():
        raise ValueError("Cannot replace completed results")
    return [dict(label=f"cs-{stage}", ids=list(CASES), dtype="bfloat16")]


def check_row(r: Row) -> Row:
    return dict(case=r["case"], arm=r["arm"], variant="check", position=r["position"], layer=0,
                self_error=r["self_error"], detail=compact(r), **dict.fromkeys(LABELS, ""))


def checks(rows: list[Row]) -> list[Row]:
    term = [json.loads(r["detail"]) for r in rows[:len(steer.check_order())]]
    if [(r["case"], r["arm"]) for r in term] != steer.check_order():
        raise ValueError("Require all D15 and I20 term checks first")
    for source, saved in zip(term, rows):
        if any(str(saved[k]) != str(v) for k, v in check_row(source).items()):
            raise ValueError("Unexpected term row")
    steer.validate_check(term)
    return term


def measurements(stage: str, model: Any, tokenizer: Any, stats: Row) -> Iterator[Row]:
    stats["inputs_sha256"] = FROZEN
    terms = []
    for row in steer.check_method(model, tokenizer, steer.check_order(), []):
        terms.append(row)
        yield check_row(row)
    steer.validate_check(terms)
    stats["method_passed"] = steer.passes(terms)
    if not stats["method_passed"]:
        return
    ids = token_ids(tokenizer, inputs()["readout"]["tokens"])
    stats.update(token_ids=ids, seeds=[] if stage == "rebuild" else list(SEEDS))
    if stage == "stability":
        yield from stability.measure(model, ids, stats)
    elif stage == "midpoint":
        yield from midpoint.measure(model, ids, stats)
    elif stage == "rebuild":
        yield from rebuild.measure(model, ids, stats)
    else:
        raise ValueError("No registered measurement")


def execute(stage: str, path: Path, stats: Row) -> None:
    run_hosted(stage, path, stats, MODEL, measurements)
    if stage == "midpoint" and time.time() + 60 < int(os.environ["STOP_INFERENCE_AT"]):
        # Bind the next plan to the file hash without loading its arrays in this test.
        try:
            stats["next_release"] = release.lookup()
        except Exception as exc:
            # A metadata error cannot delete or invalidate a completed midpoint test.
            stats["metadata_error"] = type(exc).__name__


def validate(stage: str, rows: list[Row], worker: Row) -> None:
    model, pin = resolve_pinned_model(MODEL)
    if (not rows or worker["status"] != "exploratory" or worker["stage"] != stage or worker["rows"] != len(rows)
            or worker["revision"] != pin or worker["model"] != model or worker["dtype"] != "bfloat16"
            or worker["inputs_sha256"] != FROZEN or worker["outcome"] != "success"
            or not str(worker["run"]).isdigit() or not re.fullmatch("[0-9a-f]{40}", worker["commit"])
            or any(set(r) != set(FIELDS) or any(r[k] != worker[k] for k in COMMON[:6]) for r in rows)):
        raise ValueError("Unmatched observations or worker")
    term = checks(rows)
    body = rows[len(term):]
    allowed = steer.passes(term)
    if allowed != worker["method_passed"] or allowed != bool(body):
        raise ValueError("Term check did not authorize these measurements")
    if not allowed:
        return
    ids = worker["token_ids"]
    if (len(set(ids)) != 4 or len(ids) != 4 or worker["seeds"] != ([] if stage == "rebuild" else list(SEEDS))
            or not worker["checks"] or any(r["error"] != 0 for r in worker["checks"])):
        raise ValueError("Missing method checks")
    if stage == "stability":
        stability.check_vectors(worker)
        order = stability.ordered()
    elif stage == "midpoint":
        midpoint.check_vectors(worker)
        order = midpoint.ordered()
    elif stage == "rebuild":
        rebuild.validate(body, worker)
        return
    else:
        raise ValueError("Unknown follow-up")
    validate_predictions(body, worker, order)


def validate_predictions(body: list[Row], worker: Row, order: list[tuple[str, str, str]]) -> None:
    """Check the complete sequence, site and independent interventions for final-token edits."""
    ids = worker["token_ids"]
    if len(ids) != 4 or len(set(ids)) != 4:
        raise ValueError("Wrong number of token identifiers")
    if [(r["case"], r["arm"], r["variant"]) for r in body] != order:
        raise ValueError("Incomplete, duplicated or unordered observations")
    prompt = list(order[0][:2])
    variants = [v for c, a, v in order if [c, a] == prompt and v != "base"]
    if worker["checks"] != [dict(prompt=prompt, variant=v, error=0.0) for v in (variants[0], variants[-1])]:
        raise ValueError("Both changed predictions must match individual interventions")
    positions = {}
    for r in body:
        predict.check_read(r, ids)
        key = r["case"], r["arm"]
        if (int(r["layer"]) != LAYER or positions.setdefault(key, int(r["position"])) != int(r["position"])
                or r["detail"] != "{}"):
            raise ValueError("Wrong intervention site")


def finish(stats: Row, rows: list[Row]) -> None:
    collect_worker(stats, rows, ROOT, FIELDS, validate)


def collect_worker(stats: Row, rows: list[Row], root: Path, fields: list[str],
                   check: Callable[[str, list[Row], Row], None]) -> None:
    """Keep the whole attempt, park the request and never mix workers."""
    stage, run = stats["stage"], stats["run"]
    folder = root / "status"
    partial = bool(stats["missing"] or stats["failed"])
    if not partial:
        worker = json.loads((folder / f"{run}-cs-{stage}.json").read_bytes())
        partial = bool(worker.get("stopped_for_upload"))
        if not partial:
            check(stage, rows, worker)
    dest = folder / f"{run}-partial.csv" if partial else root / f"{stage}.csv"
    if dest.exists():
        raise ValueError("Cannot overwrite a worker")
    if rows:
        sync(dest, table(fields, rows), False)
    stats.update(rows=len(rows), partial=partial)
    save(folder / f"{run}-request.json", stats)
    save(REQUEST, dict(status="exploratory", stage="park", case_ids=[], timeout=5,
                       minutes_before=stats["minutes_before"],
                       note=f"Offline after exploratory run {run}. See {root.name}/jobs.csv for total usage."))
    print("Saved", len(rows), "observations. Partial:", partial)
