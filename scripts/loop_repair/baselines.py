"""Exploratory matched archival inputs for two alternative explanations. No model calls."""

from __future__ import annotations

import re
import subprocess
from importlib.metadata import version

from . import DATA, ROOT, Row, read
from .bank import SIDES, code, packed, unpack
from .collect import hash_bytes, preserve

SHA = "fc81791c5b9821ac4605336a6cf12cf763a25a57"
FOLDER = "data/exploratory/concept_test/raw/51444093595"
OLD = DATA / "hosted" / "archive.json.gz"
FREQUENCY = DATA / "unigrams.json.gz"


def archive() -> Row:
    import json
    bank = unpack()
    expected = {r["id"]: r["pair"] for r in bank["rows"] if r["panel"] == "examples"}
    sources, models, data = {}, {}, {}
    for model in ("base", "chat"):
        table: Row = {}
        for number in range(2):
            path = f"{FOLDER}/{model}-edits-{number}.json"
            raw = subprocess.check_output(["git", "show", f"{SHA}:{path}"], cwd=ROOT)
            sources[path] = hash_bytes(raw)
            from_branch = json.loads(raw)
            if not from_branch["complete"] or models.setdefault(model, from_branch["model"]) != from_branch["model"]:
                raise ValueError("Incomplete or inconsistent archive")
            for r in from_branch["rows"]:
                k = expected[r["id"]]
                new = bank["pairs"][k]
                arms = {}
                for s in SIDES:
                    original = r["before"][s]
                    if code(original["text"]) != new[s] or original["text"] != bank["prompts"][new[s]]:
                        raise ValueError("Text changed across studies")
                    arms[s] = dict(prompt_id=new[s], first=original["first"], care_first=original["care_first"],
                                   n=len(original["token_ids"]), phrase_pieces=len(original["span"]))
                if k in table:
                    raise ValueError("Repeated prompt set")
                table[k] = dict(id=r["id"], source=path, **arms)
        data[model] = table
    if set(data["base"]) != set(data["chat"]) or len(data["base"]) != 9:
        raise ValueError("Unmatched archive")
    return dict(status="exploratory", sha=SHA, sources=sources, models=models, data=data)


def words(text: str) -> list[str]:
    """Lower-case Unicode words only. Keep internal apostrophes. Skip numbers."""
    return re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)*", text.casefold())


def frequencies() -> Row:
    from wordfreq import zipf_frequency

    if version("wordfreq") != "3.1.1":
        raise ValueError("Use the recorded word-frequency tables")
    bank = unpack()
    languages = read(DATA / "frequency_settings.json")
    vocabulary: dict[str, set[str]] = {}
    for p in bank["pairs"].values():
        if not p["guide"]:
            continue
        lang = languages["by_group"].get(p["group"], "en")
        for side in SIDES:
            vocabulary.setdefault(lang, set()).update(words(bank["prompts"][p[side]]))
    table = {lang: {w: zipf_frequency(w, lang, wordlist="best", minimum=0.) for w in sorted(terms)}
             for lang, terms in vocabulary.items()}
    versions = {name: version(name) for name in ("wordfreq", "ftfy", "langcodes", "msgpack", "regex")}
    return dict(status="exploratory", vocabulary=table, packages=versions,
                source="https://pypi.org/project/wordfreq/3.1.1/",
                attribution="Robyn Speer, wordfreq 3.1.1, data shared under CC BY-SA 4.0",
                license="https://creativecommons.org/licenses/by-sa/4.0/")


if __name__ == "__main__":
    preserve(OLD, packed(archive()))
    preserve(FREQUENCY, packed(frequencies()))
    print("paired archival examples", len(unpack(OLD)["data"]["base"]))
    print("single-word estimates", {k: len(v) for k, v in unpack(FREQUENCY)["vocabulary"].items()})
