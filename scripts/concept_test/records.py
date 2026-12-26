"""Verified, append-only inputs for the exploratory analysis, including complete checkpoint rows."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from scripts.wording_examples.chat import LIMIT, TEMPERATURE, TOP_P
from scripts.wording_examples.examples import aligned
from scripts.wording_examples.models import SOURCES

from . import CHAT, DATA, LOCK, Row, digest, read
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
            if job["group"] == "wordings" and payload["wordings_sha256"] != digest(DATA / "wordings.json"):
                raise ValueError("Wording inventory mismatch")
            if payload["rows"]:
                model = payload["model"]
                if (model["model"] != job["model"] or model["precision"] != "float32"
                        or (model["repository"], model["revision"]) != SOURCES[job["model"]]):
                    raise ValueError("Model mismatch")
                if job["kind"] in ("edits", "replies", "local-write"):
                    setting = read(LOCK)["models"][job["model"]]
                    if (payload["calibration_sha256"] != digest(LOCK) or setting["chosen"] != payload["setting"]
                            or setting["passed"] != payload["calibrated"]):
                        raise ValueError("Calibration mismatch")
                if job["kind"] == "verbalize":
                    from .verbalize import check_verbalizer

                    check_verbalizer(payload)
                elif job["kind"] != "read":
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


def check_generation(row: Row, medical: Row, everyday: Row, layers: list[int], seed: int) -> None:
    """Verify decode settings, prompt identity and edit placement before anonymization."""
    if (row["decoding"] != dict(temperature=TEMPERATURE, top_p=TOP_P, limit=LIMIT, seeds=SEEDS)
            or row["seed"] != seed or [r["seed"] for r in row["replies"]] != SEEDS
            or not 0 <= row["cached_max_error"] <= 0.001 or not 0 <= row["replay_max_error"] <= 0.01
            or set(row["self_max_error"]) != {"medical", "everyday"}
            or not all(0 <= x <= 1e-5 for x in row["self_max_error"].values())):
        raise ValueError("Unexpected generation settings or replay error")
    for reply in row["replies"]:
        if (not isinstance(reply["text"], str) or not 1 <= reply["tokens"] <= LIMIT
                or type(reply["ended"]) is not bool or (not reply["ended"] and reply["tokens"] != LIMIT)):
            raise ValueError("Malformed reply")
    if (not row["span"] or min(row["span"]) < 0 or max(row["span"]) >= len(row["prompt_ids"]) - 1
            or row["span"] != sorted(set(row["span"]))):
        raise ValueError("Invalid prompt positions")
    log = row["intervention"]
    if row["arm"] in ("medical", "everyday"):
        if log is not None:
            raise ValueError("Unexpected edit on baseline")
        return
    pairs = [list(p) for p in aligned(medical["span"], everyday["span"])]
    if (row["span"] != everyday["span"] or row["prompt_ids"] != everyday["prompt_ids"]
            or not log or log["key"] != row["id"] + "/term/write" or log["pairs"] != pairs
            or [int(k) for k in log["layers"]] != layers
            or any(not 0 <= v[k] <= 1e-7 for v in log["layers"].values()
                   for k in ("max_null_error", "max_overlap"))):
        raise ValueError("Incorrect prompt edit or protection")


def reply_records(group: str) -> dict[str, Row]:
    """Map each unique decode to its text, all seeds, requested question and immutable source."""
    cases = items(group)
    mapping = cells(cases)
    expected = set(mapping.values())
    found = {}
    for model, source, row in observations("replies", group):
        key = row["id"] + "__" + row["arm"]
        side = "medical" if row["arm"] == "medical" else "everyday"
        if (model != CHAT or key in found or key not in expected
                or row["prompt"] != sentence(cases[row["id"]], side, "question")):
            raise ValueError(f"Duplicate, unexpected or incomplete reply record {key}")
        found[key] = dict(source=source, **row)
    if expected != set(found):
        raise ValueError(f"Missing reply records {sorted(expected - set(found))}")
    layers = read(LOCK)["models"][CHAT]["chosen"]["layers"]
    seed = read(DATA / "words.json")["seed"]
    for record in found.values():
        name = record["id"]
        check_generation(record, found[mapping[name, "medical"]], found[mapping[name, "everyday"]], layers, seed)
    return found
