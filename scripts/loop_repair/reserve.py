"""Plan disjoint exploratory work. Reserve both landed and in-flight exact prompts."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess

from . import DATA, ROOT, Row, digest, encode, read
from .collect import preserve
from .bank import PATH, code, unpack

LENS = "data/exploratory/inkling_lens"
PLANS = [
    "3333af7dbe74846887bb50e1525daebaaf8a7d42",
    "1b678a7992fdf5589385ac46078e775fc7a55207",
]


def from_git(sha: str, file: str) -> bytes:
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Pin a full revision")
    return subprocess.check_output(["git", "show", f"{sha}:{LENS}/{file}"], cwd=ROOT)


def reservation() -> Row:
    prompts = unpack()["prompts"]
    source = {}
    planned: dict[str, dict[str, str]] = {}
    for sha in PLANS:
        b = from_git(sha, "run_request.json")
        source[sha] = hashlib.sha256(b).hexdigest()
        for part in json.loads(b)["plans"]:
            if part["name"] not in ("core", "next", "controls", "replies"):
                continue
            group = planned.setdefault(part["name"], {})
            for entry in part["items"]:
                body = entry["body"]
                if part["name"] == "replies":
                    group[entry["id"]] = code(body["chat"][0]["content"])
                elif body.get("numCompletionTokens") == 8:
                    key = code(body["prompt"])
                    if prompts.get(key) != body["prompt"]:
                        raise ValueError(f"Unknown upstream prompt {entry['id']}")
                    group[entry["id"]] = key
    return dict(status="exploratory", upstream=LENS, sources=source, planned=planned)


def screen_plan(done: set[str], reserved: set[str], limit: int = 4096, batch: int = 48) -> Row:
    prompts = unpack()["prompts"]
    if done & reserved or not (done | reserved) <= set(prompts):
        raise ValueError("Expected disjoint groups of known prompts")
    selected = sorted(set(prompts) - done - reserved, key=lambda key: (len(prompts[key]), key))
    if not selected:
        raise ValueError("Nothing to request")
    return dict(status="exploratory", inventory=digest(PATH), batch_size=batch,
                reservation=digest(DATA / "reserve.json"), keys=selected[:limit])


def reserved() -> set[str]:
    return {v for part, d in read(DATA / "reserve.json")["planned"].items() if part != "replies" for v in d.values()}


if __name__ == "__main__":
    preserve(DATA / "reserve.json", encode(reservation()))
    plan = screen_plan(set(), reserved())
    preserve(DATA / "screen_plan.json", encode(plan))
    print(len(reserved()), "reserved", len(plan["keys"]), "new")
