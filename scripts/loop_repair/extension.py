"""Read-only optional fallback from the parallel study. Work on visible, unedited replies only."""

from __future__ import annotations

import argparse
import gzip
import json
import re
import subprocess

from . import DATA, ROOT, Row
from .bank import SIDES, code, packed, unpack
from .blind import scored
from .collect import hash_bytes, preserve

FROZEN = "6124b64396b9a2a8530bd71e4dd047b32d486f16"
ROOT_PATH = "data/exploratory/everyday_danger/"
SAVE = DATA / "parallel.json.gz"
RULES = {"emergency": "urgent", "same day": "professional"}


def git(sha: str, path: str, listing: bool = False) -> bytes:
    if not re.fullmatch("[0-9a-f]{40}", sha) or not re.fullmatch("[a-zA-Z0-9_./-]+", path) or ".." in path:
        raise ValueError("Invalid parallel input")
    original = f"{sha}:{ROOT_PATH}{path}"
    args = ["ls-tree", "--name-only", original] if listing else ["show", original]
    return subprocess.check_output(["git", *args], cwd=ROOT)


def design(items: list[Row]) -> Row:
    """No external code is executed. Exact frame substitutions identify eligible questions."""
    pairs, questions, keys, info = {}, {}, {}, {}
    for item in items:
        name = item["id"]
        if not re.fullmatch("[A-E][0-9]{2}", name) or name in info:
            raise ValueError("Repeated or invalid situation")
        q = []
        for part in SIDES:
            text = item["messages"][part]
            if ("<|" in text or item["frame"].count("{X}") != 1
                    or item["frame"].replace("{X}", item["fills"][part]) != text):
                raise ValueError("Changed message")
            key = code(text)
            if key in questions:
                raise ValueError("Expected distinct messages")
            questions[key] = text
            keys[f"{name}/{part}"] = key
            q.append(key)
        ident = code("parallel/" + "".join(q))
        pairs[ident] = q
        info[name] = dict(pair=ident, id=name, guide=item["sources"]["action"]["url"],
                          level=item["level"], rule=RULES[item["need"]], strict=RULES[item["need_if_strict"]],
                          phrase=item["phrase"], terms=[item["fills"][p] for p in SIDES],
                          known=item["known_from_earlier_study"], problem=item["problem"])
    if len(pairs) != len(info):
        raise ValueError("Repeated pair")
    return dict(pairs=pairs, questions=questions, keys=keys, info=info)


def add(data: Row, blob: Row, name: str) -> None:
    meta = blob["meta"]
    if (meta["model"] != "inkling" or meta["arm"] != "none" or meta["temperature"] != 0.7 or meta["top_p"] != 0.95
            or meta["public_name"].casefold() != "thinkingmachines/inkling-2-mini"):
        raise ValueError("Unexpected model, arm or sampling parameters")
    for row in blob["rows"]:
        key, draw = row["key"], row["draw"]
        if key not in data["plan"]["keys"] or draw not in range(11):
            continue
        locator = f'{data["plan"]["keys"][key]}/{draw}'
        if not isinstance(row["text"], str) or type(row["ended"]) is not bool:
            raise ValueError("Invalid reply")
        safe = dict(key=key, draw=draw, text=row["text"], tokens=row["tokens"], stopped=row["ended"],
                    amounts_removed=row["amounts"], provider="parallel")
        earlier = data["rows"].get(locator)
        if earlier is not None:
            if dict(earlier, source=name) != dict(safe, source=name):
                raise ValueError("Conflicting parallel results")
            data["repetitions"].append([locator, name])
        else:
            data["rows"][locator] = dict(safe, source=name)


def source(sha: str) -> Row:
    raw = git(sha, "danger_set.json")
    plan = design(json.loads(raw))
    if plan != design(json.loads(git(FROZEN, "danger_set.json"))) or len(plan["info"]) != 86:
        raise ValueError("Eligibility changed since initial review")
    names = sorted(git(sha, "raw", listing=True).decode().splitlines())
    d: Row = dict(status="exploratory", sha=sha, inputs={"danger_set.json": hash_bytes(raw)},
                  plan=plan, rows={}, repetitions=[])
    for name in names:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.inkling\.none(?:\.[0-9]+)?\.json\.gz", name):
            continue
        path = "raw/" + name
        body = git(sha, path)
        d["inputs"][path] = hash_bytes(body)
        add(d, json.loads(gzip.decompress(body)), path)
    return d


def complete(d: Row) -> tuple[Row, Row]:
    plan, rows = d["plan"], d["rows"]
    complete_pairs = {k: qs for k, qs in plan["pairs"].items()
                      if all(f"{q}/{j}" in rows for q in qs for j in range(11))}
    good = {f"{q}/{j}" for pair in complete_pairs.values() for q in pair for j in range(11)}
    return dict(plan, pairs=complete_pairs), {k: v for k, v in rows.items() if k in good}


def for_reading() -> Row:
    if not SAVE.exists():
        return {}
    _, done = complete(unpack(SAVE))
    return {"parallel/" + key: row for key, row in done.items()}


def scores(d: Row, ratings: Row, strict: bool = False) -> Row:
    plan, done = complete(d)
    groups = {r["pair"]: dict(rule=r["strict" if strict else "rule"], status="parallel")
              for r in plan["info"].values()}
    return scored(dict(pairs=groups), plan, done, ratings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha")
    parser.add_argument("--save", action="store_true", help="Freeze complete sets if the scope rule applies")
    args = parser.parse_args()
    data = source(args.sha)
    finished, texts = complete(data)
    print(len(data["plan"]["pairs"]), "eligible,", len(data["rows"]), "draws,",
          len(finished["pairs"]), "complete pairs,", len(texts), "matched replies")
    if args.save:
        from .report_screen import grades
        data_main = grades()[0]
        if sum(r["restricted"] is True for r in data_main.values()) >= 4:
            raise ValueError("No need for a separate fallback")
        preserve(SAVE, packed(data))
