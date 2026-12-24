"""One exploratory GitHub Actions worker. Atomic checkpoints contain whole rows only."""

from __future__ import annotations

import os
import resource
import time
from collections.abc import Iterator
from pathlib import Path

from scripts.wording_examples.models import Model
from scripts.wording_examples.worker import provenance

from . import BRANCH, DATA, LOCK, REPO, REQUEST, Row, digest, read, write
from .request import validate
from .runtime import load_lens


def measure(job: Row, record: Row) -> Iterator[Row]:
    from scripts.wording_examples.chat import Chat

    from .calibration import checked_lock, run

    record["inference"] = {"environment": "GitHub Actions, standard ubuntu-latest CPU"}
    if job["kind"] == "verbalize":
        from .verbalize import run as verbalize

        yield from verbalize(job, record)
        return
    model = Chat() if job["kind"] == "replies" else Model(job["model"])
    record["model"] = model.record()
    print(record["model"], flush=True)
    if job["kind"] == "read":
        from .readers import classify

        yield from classify(model, job)
        return
    lens = load_lens(model)
    record["lens"] = lens.info
    print(lens.info, flush=True)
    if job["kind"] == "calibrate":
        yield from run(model, lens)
    else:
        from .edits import experiment

        settings = checked_lock()["models"][model.name]
        record.update(calibration_sha256=digest(LOCK), calibrated=settings["passed"], setting=settings["chosen"])
        if job["kind"] == "local-write":
            from .local_write import run as local_write

            yield from local_write(model, lens, job["items"], settings["chosen"])
        else:
            yield from experiment(model, lens, job, settings["chosen"])


def main() -> None:
    env = os.environ
    if (env.get("GITHUB_ACTIONS") != "true" or env.get("GITHUB_REF_NAME") != BRANCH
            or env.get("GITHUB_REPOSITORY") != REPO or env.get("GITHUB_RUN_ATTEMPT") != "1"
            or env.get("GITHUB_EVENT_NAME") != "push"):
        raise SystemExit("Only the approved push on a hosted runner may measure")
    event = read(Path(env["GITHUB_EVENT_PATH"]))
    if event["created"] or event["repository"]["visibility"] != "public":
        raise SystemExit("Repository must be public and the ref must already exist")
    config = read(REQUEST)
    validate(config)
    job, = [r for r in config["jobs"] if r["label"] == env["LABEL"]]
    target = Path(env["OUTPUT_DIR"]) / (job["label"] + ".json")
    start = time.monotonic()
    record: Row = dict(meta=provenance(), job=job, request_sha256=digest(REQUEST),
                       pins_sha256=digest(DATA / "pins.json"), complete=False, rows=[])
    if job["group"] == "wordings":
        from .sources import MAPPING, checked_rows

        checked_rows()
        record["wordings_sha256"] = digest(MAPPING)

    def save() -> None:
        record["meta"].update(seconds=round(time.monotonic() - start, 2),
                              peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        write(target, record, indent=None)

    save()
    import torch

    with torch.inference_mode():
        for row in measure(job, record):
            record["rows"].append(row)
            save()
            print(job["label"], len(record["rows"]), "rows", record["meta"]["seconds"], "s")
    if not record["rows"]:
        raise ValueError("Empty measurement")
    record["complete"] = True
    save()


if __name__ == "__main__":
    main()
