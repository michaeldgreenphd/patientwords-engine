"""Exploratory test 3. Use one pinned public dictionary after block 20, without editing entries."""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from typing import Any

from .. import Row
from ..lessons import dictionary, exchange, groups, scope, states
from ..readout import compact
from . import TRAIN, VERSIONS, Key, predict, release, retention

PIN = dict(dictionary_revision=release.REVISION, dictionary_sha256="f3cee0d393bc046706c1812c5e921c92774d8641cf11f767d4716fc1b9e48b1c")
LAYER = release.LAYER
TEST_KEYS = tuple(states.keys("test", "case"))


def squared_differences(key: Key, original: dict[Key, Any], rebuilt: dict[Key, Any]) -> Row:
    ref = key[0], "clinical"
    before = original[ref].double() - original[key].double()
    after = rebuilt[ref].double() - rebuilt[key].double()
    return dict(length2=before.square().sum().item(), error2=(before - after).square().sum().item())


def signs(original: dict[Key, Any], book: dictionary.Dictionary) -> list[Row]:
    """Only after both tests pass, select on training data and export indices and signs only."""
    import torch

    deltas = []
    for cid in TRAIN:
        clinical = book.encode(original[cid, "clinical"])
        others = [book.encode(original[c, a]) for c, a in states.keys("train", "case")
                  if c == cid and a != "clinical"]
        deltas.append(clinical - torch.stack(others).mean(0))
    means = torch.stack(deltas).mean(0).tolist()
    chosen = retention.select(means)
    diff = []
    for c, a in retention.PAIRS:
        delta = book.encode(original[c, "clinical"]) - book.encode(original[c, a])
        diff.append(delta[chosen].tolist())
    return [dict(index=idx, train=retention.sign(means[idx]),
                 test=[retention.sign(d[i]) for d in diff[:12]],
                 controls=[retention.sign(d[i]) for d in diff[12:]]) for i, idx in enumerate(chosen)]


def measure(model: Any, ids: list[int], stats: Row) -> Iterator[Row]:
    book = dictionary.fetch([PIN], stats, filename=release.FILENAME)
    data = groups()
    prompts = {k: predict.capture(model, data[k[0]]["prompts"][k[1]], k, LAYER) for k in scope.ordered()}
    original = {k: p.vector for k, p in prompts.items()}
    rebuilt, records = {}, {}
    previous = []
    for k, x in original.items():
        rebuilt[k], detail = book.rebuild(x)
        distances = [(v - x.double()).square().sum().item() for v in previous]
        records[k] = dict(detail, distances=compact(distances), state_sha256=predict.stamp(x.float()))
        previous.append(x.double())

    # Use paired donors from one other situation. All three donors are rebuilt.
    stats["checks"], stats["discarded"] = [], []
    saved = []
    for key, prompt in prompts.items():
        donors = {}
        if key in VERSIONS:
            src, dst, clean, corrupt = exchange.assignments(*key, "forward", exchange.donors()[key[0]])
            if dst != key:
                raise ValueError("Unexpected recipient")
            donors = dict(same=src, clean=clean, corrupt=corrupt)
        changes = {name: rebuilt[source] for name, source in donors.items()}
        checks = stats["checks"] if key == VERSIONS[0] else None
        for row in predict.batch(model, prompt, changes, ids, checks, discarded=stats["discarded"]):
            name = row["variant"]
            row["detail"] = compact(records[key] if name == "base" else dict(donor=donors[name]))
            saved.append(dict(row, run=stats["run"]))
            yield row
    if not retention.step_a(saved)["passed"]:
        return

    # Rebuild each side separately, reusing the four clinical prompts.
    for key in TEST_KEYS:
        checks = stats["checks"] if key == TEST_KEYS[0] else None
        _, row = predict.batch(model, prompts[key], {"rebuilt": rebuilt[key]}, ids, checks,
                               discarded=stats["discarded"])
        if key in VERSIONS:
            row["detail"] = compact(squared_differences(key, original, rebuilt))
        saved.append(dict(row, run=stats["run"]))
        yield row
    if retention.step_b(saved)["passed"]:
        stats["entries"] = signs(original, book)


def validate(rows: list[Row], worker: Row) -> None:
    if (worker["dictionary"] != dictionary.REPOSITORY or worker["file"] != release.FILENAME
            or any(worker[k] != v for k, v in PIN.items())):
        raise ValueError("Dictionary pin or site changed")
    expected = []
    for c, a in scope.ordered():
        expected.append((c, a, "base"))
        if (c, a) in VERSIONS:
            expected.extend((c, a, v) for v in retention.COPIES)
    actual = [(r["case"], r["arm"], r["variant"]) for r in rows]
    if actual[:len(expected)] != expected:
        raise ValueError("Missing or repeated copy")
    checks = [dict(prompt=list(VERSIONS[0]), variant=v, error=0.0) for v in ("same", "corrupt")]
    replays = {k: [list(retention.COPIES) if k in VERSIONS else []] for k in scope.ordered()}
    if retention.step_a(rows)["passed"]:
        for k in TEST_KEYS:
            replays[k].append(["rebuilt"])
        expected.extend((c, a, "rebuilt") for c, a in TEST_KEYS)
        checks.append(dict(prompt=list(TEST_KEYS[0]), variant="rebuilt", error=0.0))
    if actual != expected or worker["checks"] != checks:
        raise ValueError("Unexpected step or missing single intervention check")
    predict.check_replays(worker["discarded"], replays)
    positions = {}
    for r in rows:
        key = r["case"], r["arm"]
        predict.check_read(r, worker["token_ids"])
        if int(r["layer"]) != LAYER or positions.setdefault(key, r["position"]) != r["position"]:
            raise ValueError("Unexpected intervention site")
        name = r["variant"]
        detail = json.loads(r["detail"])
        if name == "base":
            distances = json.loads(detail["distances"])
            if (len(distances) != len(positions)-1 or not all(0 <= x < math.inf for x in distances)
                    or not 0 <= detail["sse"] < math.inf or not 0 <= detail["active"] <= dictionary.WIDTH
                    or not -1.000001 <= detail["cosine"] <= 1.000001 or len(detail["state_sha256"]) != 64):
                raise ValueError("Invalid reconstruction inputs")
        elif name in retention.COPIES:
            src, _, clean, corrupt = exchange.assignments(*key, "forward", exchange.donors()[key[0]])
            if tuple(detail["donor"]) != {"same": src, "clean": clean, "corrupt": corrupt}[name]:
                raise ValueError("Wrong donor")
    retention.result(rows, worker)
