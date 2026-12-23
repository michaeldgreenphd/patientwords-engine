"""Verified, append-only inputs for the exploratory analysis, including complete checkpoint rows."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from scripts.wording_examples.models import SOURCES

from . import DATA, LOCK, Row, digest, read
from .inputs import items, sentence
from .replies import SEEDS, cells


def archives() -> Iterator[tuple[Path, Row]]:
    """Only rows covered by a CI receipt. Reject any extra or modified file."""
    root = DATA / "raw"
    if not root.is_dir():
        raise ValueError("Missing raw measurements")
    for folder in sorted(root.iterdir()):
        receipt = read(folder / "receipt.json")
        request = folder / "request.json"
        if receipt["run"] != folder.name or receipt["request_sha256"] != digest(request):
            raise ValueError(f"Run mismatch in {folder}")
        requested = {j["label"]: j for j in read(request)["jobs"]}
        names = {"request.json", "receipt.json"}
        for entry in receipt["artifacts"]:
            label = entry["label"]
            path = folder / f"{label}.json"
            names.add(path.name)
            if digest(path) != entry["sha256"]:
                raise ValueError(f"Changed CI output {path}")
            payload = read(path)
            job = payload["job"]
            if (requested.pop(label) != job or payload["meta"]["commit"] != receipt["commit"]
                    or payload["meta"]["run"] != receipt["run"] or payload["meta"]["label"] != label
                    or payload["complete"] != entry["complete"] or len(payload["rows"]) != entry["rows"]
                    or payload["request_sha256"] != receipt["request_sha256"]
                    or payload["pins_sha256"] != digest(DATA / "pins.json")):
                raise ValueError(f"Inconsistent record {path}")
            if payload["rows"]:
                model = payload["model"]
                if (model["model"] != job["model"] or model["precision"] != "float32"
                        or (model["repository"], model["revision"]) != SOURCES[job["model"]]):
                    raise ValueError("Model mismatch")
                if job["kind"] in ("edits", "replies"):
                    setting = read(LOCK)["models"][job["model"]]
                    if (payload["calibration_sha256"] != digest(LOCK) or setting["chosen"] != payload["setting"]
                            or setting["passed"] != payload["calibrated"]):
                        raise ValueError("Calibration mismatch")
                if job["kind"] != "read":
                    pin = read(DATA / "pins.json")["lenses"][job["model"]]
                    if not pin.items() <= payload["lens"].items():
                        raise ValueError("Lens mismatch")
            yield path, payload
        if (names != {p.name for p in folder.iterdir()}
                or sorted("exploratory-concept-" + name for name in requested) != receipt["missing"]):
            raise ValueError(f"Unaccounted files in {folder}")


def observations(kind: str, group: str) -> Iterator[tuple[str, str, Row]]:
    for path, data in archives():
        job = data["job"]
        if (job["kind"], job["group"]) == (kind, group):
            for i, row in enumerate(data["rows"]):
                yield job["model"], f"{path.relative_to(DATA)}#/rows/{i}", row


def reply_records(group: str) -> dict[str, Row]:
    """Map each unique decode to its text, all seeds, requested question and immutable source."""
    cases = items(group)
    expected = set(cells(cases).values())
    found = {}
    for _, source, row in observations("replies", group):
        key = row["id"] + "__" + row["arm"]
        side = "medical" if row["arm"] == "medical" else "everyday"
        if (key in found or key not in expected or [r["seed"] for r in row["replies"]] != SEEDS
                or row["prompt"] != sentence(cases[row["id"]], side, "question")):
            raise ValueError(f"Duplicate, unexpected or incomplete reply record {key}")
        found[key] = dict(source=source, **row)
    if expected != set(found):
        raise ValueError(f"Missing reply records {sorted(expected - set(found))}")
    return found
