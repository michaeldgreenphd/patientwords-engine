"""Validate a branch-only exploratory run request and reserve time before loading anything."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import CONTROL, COUNT, DATA, REQUEST, STAGES, Row, cases
from .continuation import Remaining
from .readout import compact
from .records import read_csv
from .rules import candidates, groups, promoted, supported
from .transfer import ORDER, RERUN

LIMIT = 1200
OVERHEAD = 5 + 15  # Limits on the setup and collection jobs.
MAX_TIMEOUT = {"check": 5, "smoke": 30, "stage1": 115, "stage2": 150, "stage3": 100,
               "paths": 100, "fresh": 100, "park": 5, "rerun": 230}
RUN_STAGES = (*STAGES, "paths", "fresh", "rerun")


def request() -> Row:
    return json.loads(REQUEST.read_text(encoding="utf-8"))


def smoke_record() -> Row:
    records = sorted((DATA / "status").glob("*-bfloat16.json"))
    if not records:
        raise ValueError("No bfloat16 smoke record")
    stats = json.loads(records[-1].read_text(encoding="utf-8"))
    if stats.get("outcome") != "success" or not stats.get("verified") or stats.get("dtype") != "bfloat16":
        raise ValueError("Bfloat16 smoke did not pass")
    return stats


def layer_choices() -> dict[str, list[int]]:
    return candidates(read_csv("stage1"), read_csv("stage2"), cases())


def missing_cases(stage: str) -> set[str]:
    """Allow recovery only for planned cases without a single committed observation."""
    if stage not in ("stage1", "stage2"):
        raise ValueError("Recovery is limited to the screen and layer tests")
    coverage = json.loads((DATA / "status/coverage.json").read_text(encoding="utf-8"))[stage]
    if not coverage["partial"]:
        raise ValueError("Cannot retry a complete stage")
    return set(coverage["case_ids"]) - {r["case"] for r in read_csv(stage)}


def rerun_item(ids: list[str], finish_from: str | None = None) -> Row:
    """Never remeasure a saved test. Only unfinished B1 layers may precede the next case."""
    rows = read_csv(RERUN) if (DATA / f"{RERUN}.csv").exists() else []
    frames = {cid: sorted({int(r["frame"]) for r in rows if r["case"] == cid}) for cid in ORDER}
    next_id = next((cid for cid in ORDER if len(frames[cid]) < COUNT), None)
    if finish_from is not None:
        if ids != ["B1"] or next_id != CONTROL:
            raise ValueError("Only the unfinished B1 layers may precede the final case")
        remaining = Remaining.from_rows(rows, finish_from)
        return dict(label="rerun-B1", ids=ids, dtype="bfloat16", skip=[], finish_from=remaining.source)
    if ids != [next_id] or next_id is None:
        raise ValueError("Expected the next unmeasured case in rerun order")
    return dict(label=f"rerun-{next_id}", ids=ids, dtype="bfloat16", skip=frames[next_id])


def work_items(config: Row) -> list[Row]:
    """Build a bounded matrix. Only fixed identifiers, never shell arguments, come from JSON."""
    if "study" in config:
        if config["study"] == "cs221m_weekend":
            from .weekend.runtime import work
        elif config["study"] == "cs221m_replies":
            from .openings.runtime import work
        elif config["study"] == "cs221m_bridge":
            from .bridge.runtime import work
        elif config["study"] == "cs221m_followups":
            from .followups.runtime import work
        elif config["study"] == "cs221m":
            from .lessons.runtime import work
        else:
            from .emergency.runtime import work

        return work(config)
    stage, ids, timeout = config["stage"], config["case_ids"], config["timeout"]
    if config["status"] != "exploratory" or stage not in MAX_TIMEOUT:
        raise ValueError("Unknown request")
    if type(timeout) is not int or not 1 <= timeout <= MAX_TIMEOUT[stage]:
        raise ValueError("Invalid job timeout")
    if not isinstance(ids, list) or len(ids) != len(set(ids)) or set(ids) - cases().keys():
        raise ValueError("Unknown or duplicate case")
    if bool(ids) != (stage in RUN_STAGES):
        raise ValueError("Wrong case count")
    if type(config.get("windows", True)) is not bool:
        raise ValueError("Invalid window setting")
    recover = config.get("fill_missing", False)
    if type(recover) is not bool or (recover and not set(ids) <= missing_cases(stage)):
        raise ValueError("Recovery cannot replace existing measurements or add unplanned cases")
    if stage == "smoke":
        items = [dict(label=d, ids=[], dtype=d) for d in ("bfloat16", "float32")]
    elif stage == "stage1":
        if not recover and (len(ids) < 3 or CONTROL not in ids):
            raise ValueError("Expected three shards including the negative control")
        items = [dict(label=f"screen-{i}", ids=ids[i::3], dtype="bfloat16") for i in range(min(3, len(ids)))]
    elif stage == "rerun":
        if type(config["minutes_before"]) is not int or config["minutes_before"] < 669:
            raise ValueError("Rerun budget must include the first run")
        items = [rerun_item(ids, config.get("finish_from"))]
    elif stage in ("check", "park"):
        items = [dict(label=stage, ids=[], dtype="none")]
    else:
        if stage == "stage2":
            permitted = promoted(read_csv("stage1"), cases())
            if not recover and (CONTROL not in ids or [cid for cid in ids if cid != CONTROL] != permitted[:len(ids)-1]):
                raise ValueError("Expected the strongest eligible cases plus the control")
            if recover and set(ids) - {CONTROL} - set(permitted):
                raise ValueError("Cannot recover an ineligible case")
        elif stage == "stage3":
            eligible = list(layer_choices())
            if ids != eligible[:len(ids)]:
                raise ValueError("Only holding cases may enter the head search")
        else:
            previous = groups(read_csv("stage3"))
            if any(not supported(previous.get(cid, [])) for cid in ids):
                raise ValueError("No supported head set")
        items = [dict(label=f"{stage}-{cid}", ids=[cid], dtype="bfloat16") for cid in ids]
    used = config["minutes_before"]
    if type(used) is not int or used < 0 or used + OVERHEAD + timeout * len(items) > LIMIT:
        raise ValueError("Runner-minute budget exceeded")
    return items


def authorize(config: Row, now: datetime) -> None:
    """Fail closed on repeats and on measurements outside the requested window."""
    if "study" in config:
        if config["study"] == "cs221m_weekend":
            from .weekend.runtime import authorize as check_branch
        elif config["study"] == "cs221m_replies":
            from .openings.runtime import authorize as check_branch
        elif config["study"] == "cs221m_bridge":
            from .bridge.runtime import authorize as check_branch
        elif config["study"] == "cs221m_followups":
            from .followups.runtime import authorize as check_branch
        elif config["study"] == "cs221m":
            from .lessons.runtime import authorize as check_branch
        else:
            from .emergency.runtime import authorize as check_branch

        check_branch(config, now)
        return
    if os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("GITHUB_REF_NAME") != "astra/wording-circuits":
        raise ValueError("Expected a first attempt on the exploratory branch")
    stage = config["stage"]
    if stage in RUN_STAGES:
        smoke_record()
    if stage in STAGES and (DATA / f"{stage}.csv").exists() and not config.get("fill_missing"):
        raise ValueError("Refusing to overwrite a landed stage")
    if stage == "rerun":
        if not datetime(2026, 12, 15, 14, 34, tzinfo=timezone.utc) <= now < datetime(
                2026, 12, 16, 14, 34, tzinfo=timezone.utc):
            raise ValueError("Outside the rerun window")
    elif stage not in ("check", "park"):
        stop = datetime(2026, 12, 15, 10, 15, tzinfo=timezone.utc)
        if now >= stop or (stage == "stage3" and now > stop.replace(hour=8, minute=0)):
            raise ValueError("Outside the measurement window")


def emit(path: Path, config: dict[str, Any]) -> None:
    items = work_items(config)
    authorize(config, datetime.now(timezone.utc))
    with path.open("a", encoding="utf-8") as stream:
        stream.write(f"matrix={compact(items)}\ntimeout={config['timeout']}\n")
    print(config["stage"], "jobs", len(items), "minutes reserved including prior usage",
          config["minutes_before"] + OVERHEAD + len(items) * config["timeout"])


if __name__ == "__main__":
    emit(Path(os.environ["GITHUB_OUTPUT"]), request())
