"""Hand over public model files that the author's container cannot download itself."""

from __future__ import annotations

import shutil
from pathlib import Path

from . import Row
from .worker import upload


def run(args: Row) -> tuple[Row, list[Row]]:
    from huggingface_hub import snapshot_download

    names = []
    for repo in args["models"]:
        folder = str(Path(args["output"]).parent / "model" / repo.replace("/", "--"))  # Real files, not links to a cache.
        snapshot_download(repo, allow_patterns=["*.json", "*.safetensors", "*.md", "*.txt", "*.model"], local_dir=folder)
        path = shutil.make_archive(str(Path(args["output"]) / repo.replace("/", "--")), "gztar", folder)
        upload(Path(path))
        names.append(Path(path).name)
    return dict(files=names), []
