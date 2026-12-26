"""List which public model files can be downloaded without a credential, and their hashes.

The official Gemma repositories need an accepted license and a token. This run
reads no repository secret, so it needs a public copy. A copy counts only if its
file hashes match the official listing or if it reproduces earlier measurements.
"""

from __future__ import annotations

import json
import struct
from typing import Any

import requests

from . import Row

API = "https://huggingface.co/api/models"
OFFICIAL = {"base": "google/gemma-2-2b", "chat": "google/gemma-2-2b-it"}
OTHERS = ("neuronpedia/jacobian-lens", "google/gemma-scope-2b-pt-res", "google/gemma-scope-2b-pt-transcoders",
          "mntss/gemma-scope-transcoders", "Qwen/Qwen3-1.7B", "Qwen/Qwen3-4B", "allenai/OLMo-2-0425-1B",
          "Qwen/Qwen3.5-2B-Base", "HuggingFaceTB/SmolLM3-3B-Base")


def get(url: str, **kwargs: Any) -> requests.Response:
    return requests.get(url, timeout=60, **kwargs)


def listing(repo: str) -> Row:
    """Keep the access flag, commit, precision and file hashes that the public page reports."""
    reply = get(f"{API}/{repo}", params={"blobs": "true"})
    if reply.status_code != 200:
        return dict(repo=repo, http=reply.status_code)
    data = reply.json()
    files = [dict(name=f["rfilename"], size=f.get("size"), sha256=(f.get("lfs") or {}).get("sha256"))
             for f in data.get("siblings", [])]
    keep = [f for f in files if repo in OFFICIAL.values() or repo.startswith(("unsloth", "neuronpedia"))
            or f["name"].endswith((".safetensors", "config.json", "tokenizer.json", ".yaml", ".npz"))][:400]
    return dict(repo=repo, http=200, gated=data.get("gated"), sha=data.get("sha"), modified=data.get("lastModified"),
                parameters=(data.get("safetensors") or {}).get("parameters"), files=keep, file_count=len(files))


def open_access(repo: str) -> int:
    """HTTP status of an anonymous request for the configuration file."""
    return get(f"https://huggingface.co/{repo}/resolve/main/config.json", allow_redirects=True).status_code


def precision(repo: str, name: str) -> Row:
    """Read only the header of a weights file."""
    url = f"https://huggingface.co/{repo}/resolve/main/{name}"
    first = get(url, headers={"Range": "bytes=0-7"})
    if first.status_code not in (200, 206):
        return dict(name=name, http=first.status_code)
    size = struct.unpack("<Q", first.content[:8])[0]
    header = json.loads(get(url, headers={"Range": f"bytes=8-{7 + size}"}).content)
    kinds: dict[str, int] = {}
    for key, value in header.items():
        if key != "__metadata__":
            kinds[value["dtype"]] = kinds.get(value["dtype"], 0) + 1
    return dict(name=name, tensors=kinds)


def run(args: Row) -> Row:
    result: Row = dict(official={}, copies={}, others=[])
    for role, repo in OFFICIAL.items():
        if args.get("others_only"):
            break
        official = listing(repo)
        result["official"][role] = official
        shards = {f["sha256"] for f in official.get("files", []) if f["name"].endswith(".safetensors")}
        base = repo.split("/")[1]
        found = get(API, params={"search": base, "limit": 500, "full": "false"}).json()
        names = [m["id"] for m in found if m["id"].split("/")[1].lower() == base and m["id"] != repo]
        print(role, "search results", len(found), "same name", len(names), flush=True)
        names = list(dict.fromkeys([*args.get(role, []), *names]))
        rows = []
        for name in names[:40]:
            row = listing(name)
            weights = [f for f in row.get("files", []) if f["name"].endswith(".safetensors")]
            row["same_hash"] = [f["name"] for f in weights if f["sha256"] in shards]
            row["anonymous"] = open_access(name)
            if row["anonymous"] == 200 and weights:
                row["precision"] = precision(name, weights[0]["name"])
            row["files"] = weights
            rows.append(row)
            print(name, "gated", row.get("gated"), "open", row["anonymous"], "same", row["same_hash"],
                  row.get("precision"), row.get("sha"), flush=True)
        result["copies"][role] = rows
    for repo in OTHERS:
        row = listing(repo)
        row["anonymous"] = open_access(repo)
        result["others"].append(row)
        print(repo, row.get("gated"), row["anonymous"], row.get("sha"), row.get("file_count"), flush=True)
        if repo.startswith("neuronpedia"):
            print(*[f["name"] for f in row.get("files", []) if "gemma-2" in f["name"] or "config" in f["name"]], sep="\n")
    return result
