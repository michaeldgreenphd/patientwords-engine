"""Check a run request before anything else starts, and find or make the draft release that carries the results."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

from . import BRANCH, REQUEST, Row, read

TAG = "care-barriers-transport"
KINDS = ("probe", "fetch", "search", "wildchat", "recheck")
MOST_JOBS = 40


def jobs(config: Row) -> list[Row]:
    if config.get("status") != "exploratory":
        raise ValueError("Every request is exploratory")
    items = config["jobs"]
    labels = [i["label"] for i in items]
    if len(items) > MOST_JOBS or len(labels) != len(set(labels)):
        raise ValueError("Too many jobs or a repeated label")
    for item in items:
        if set(item) - {"label", "kind", "minutes", "args"} or item["kind"] not in KINDS or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", item["label"]):
            raise ValueError("Unknown field, kind or label")
        if type(item["minutes"]) is not int or not 3 <= item["minutes"] <= 180:
            raise ValueError("Invalid time limit")
    return items


def call(method: str, path: str, body: Row | None = None) -> object:
    request = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}", method=method,
                                     data=json.dumps(body).encode() if body else None,
                                     headers={"Authorization": f"Bearer {os.environ['TOKEN']}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return json.load(answer)


def release() -> int:
    for page in (1, 2, 3):
        for item in call("GET", f"releases?per_page=100&page={page}"):  # type: ignore[attr-defined]
            if item["draft"] and item["tag_name"] == TAG:
                return item["id"]
    made = call("POST", "releases", dict(tag_name=TAG, name="Care barriers: temporary transport (encrypted, exploratory)", draft=True, prerelease=True,
                                         body="Draft only, never to be published. Encrypted hand-over files of an exploratory search; deleted when the study ends."))
    return made["id"]  # type: ignore[index]


if __name__ == "__main__":
    if os.environ.get("GITHUB_REF_NAME") != BRANCH or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise ValueError("Expected a first attempt on the study branch")
    items = jobs(read(REQUEST))
    rows = [dict(label=i["label"], kind=i["kind"], minutes=i["minutes"]) for i in items]
    number = release() if rows else 0
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as stream:
        stream.write(f"matrix={json.dumps(rows)}\ncount={len(rows)}\nrelease={number}\n")
    print("jobs", len(rows))
