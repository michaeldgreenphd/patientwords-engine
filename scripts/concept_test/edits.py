"""Exploratory fixed-setting term and last-position experiments on all specified pairs."""

from __future__ import annotations

from collections.abc import Iterator
from itertools import product
from typing import Any

from scripts.wording_examples.examples import SIDES, term_span
from scripts.wording_examples.lens import Lens
from scripts.wording_examples.models import Model

from . import DATA, Row, read
from .geometry import frame, intervention, variants, vocabulary
from .inputs import items, sentence
from .runtime import best, forward, self_check

SITES = ("term", "last")
OPERATIONS = ("write", "erase")
VERSIONS = ("protected", "plain")


def summary(model: Model, lp: Any, vocab: Row) -> Row:
    """Use the entire normalized distribution. No truncation before the log sums."""
    first = best(model, lp)
    scores = [lp[list(vocab[k].values())].double().logsumexp(0) for k in ("care", "other")]
    return dict(first=first, care_first=first["id"] in vocab["care"].values(),
                care=float(scores[0].exp()), other=float(scores[1].exp()), margin=float(scores[0] - scores[1]))


def prepare(model: Model, case: Row, chat: bool = False) -> dict[str, Row]:
    """Locate each term by offsets in exactly the sequence that went through the model."""
    from scripts.wording_examples.repairs import spot

    runs = {}
    for side in SIDES[:2] if chat else SIDES:
        entry = case["sides"][side]
        if chat:
            text = sentence(case, side, "question")
            ids, span = spot(model, {"question": entry["question"], side: entry["term"]}, side)
            if not span or span[-1] >= ids.size(1) - 1 or not ids.equal(model.prompt(text)):
                raise ValueError("Inconsistent chat layout")
        else:
            text = sentence(case, side)
            ids = model.ids(text)
            span = term_span(model, entry["frame"], entry["term"], ids)
        states, lp = model.states(ids)
        runs[side] = dict(ids=ids, states=states, logp=lp, span=span, text=text)
    return runs


def profile(model: Model, lens: Lens, record: Row) -> list[Row]:
    """Eight highest-probability tokens at the last piece of the marked term in each block."""
    rows = []
    for i, state in enumerate(record["states"]):
        lp = lens.read(state[[record["span"][-1]]], i, "jacobian")[0]
        if not lp.isfinite().all():
            raise ValueError("Invalid J-lens readout")
        rows.append(dict(layer=i, top=model.top(lp, 8)))
    return rows


def measure(model: Model, lens: Lens, case: Row, setting: Row) -> Row:
    words = read(DATA / "words.json")
    vocab = vocabulary(model, case, words)
    runs = prepare(model, case)
    arms = variants(words["controls"])
    before = {}
    checks = {}
    for side, record in runs.items():
        before[side] = dict(text=record["text"], token_ids=record["ids"][0].tolist(), span=record["span"],
                            **summary(model, record["logp"], vocab))
        if side in ("medical", "everyday"):
            positions = [*record["span"], record["ids"].size(1) - 1]
            drift = forward(model, record["ids"], {}, len(arms))[0] - record["logp"]
            checks[side] = dict(self_max_error=self_check(model, record, setting["layers"], positions),
                                batch_max_error=float(drift.abs().max()))
    named = words["naming_prefix"].format(name=vocab["name"]) + runs["everyday"]["text"]
    before["named"] = dict(text=named, **summary(model, model.logp(model.ids(named)), vocab))
    lens_words = {s: profile(model, lens, run) for s, run in runs.items()}
    space = {i: frame(lens, i, vocab) for i in setting["layers"]}
    panels = []
    for site, operation, version in product(SITES, OPERATIONS, VERSIONS):
        hooks, log, _, recipient = intervention(runs, space, setting, case["id"], site, operation,
                                                version == "protected")
        scores = forward(model, recipient["ids"], hooks, len(arms))
        result = {arm: summary(model, lp, vocab) for arm, lp in zip(arms, scores, strict=True)}
        panels.append(dict(site=site, operation=operation, version=version, diagnostics=log, arms=result))
    return dict(id=case["id"], seed=words["seed"], vocab=vocab, checks=checks, before=before,
                lens_words=lens_words, panels=panels)


def experiment(model: Model, lens: Lens, job: Row, setting: Row) -> Iterator[Row]:
    cases = items(job["group"])
    if job["kind"] == "edits":
        for key in job["items"]:
            print("Measuring", key, flush=True)
            yield measure(model, lens, cases[key], setting)
    elif job["kind"] == "replies":
        from .replies import generate

        yield from generate(model, lens, cases, job["items"], setting)
    else:
        raise ValueError("Expected an edit or reply job")
