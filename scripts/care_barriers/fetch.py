"""Hand over public word vectors that the author's container cannot download itself."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from . import Row
from .worker import upload


def run(args: Row) -> tuple[Row, list[Row]]:
    from model2vec import StaticModel

    names = []
    for repo in args["models"]:
        folder = Path(args["output"]).parent / "model" / repo.replace("/", "--")
        folder.mkdir(parents=True, exist_ok=True)
        StaticModel.from_pretrained(repo, quantize_to=args.get("quantize", "int8")).save_pretrained(str(folder))  # Smaller; the cosine changes little.
        name = f"{os.environ.get('GITHUB_RUN_ID', 'local')}-{repo.replace('/', '--')}"  # A release refuses a second file with the same name.
        path = shutil.make_archive(str(Path(args["output"]) / name), "gztar", str(folder))
        upload(Path(path))
        names.append(Path(path).name)
    return dict(files=names), []
