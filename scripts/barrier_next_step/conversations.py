"""The conversations of both sets in one form, and the prompt text that the model reads.

Set M stands in the repository (`made_up.json`). Set R stands there only as places in the dataset (`real.json`); a
runner fetches the text and checks it against the dataset's conversation hash and the SHA-256 of the replaced words.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

from . import DATA, DATASET, Row, read

VERSIONS = ("barrier", "other", "neutral")
MADE_UP, REAL, CHOSEN = DATA / "made_up.json", DATA / "real.json", DATA / "chosen.json"
LONGEST = 4000  # Tokens. Gemma 2 reads at most 4,096 tokens in every second layer.


def made_up() -> list[Row]:
    return [dict(id=i["id"], set="M", barrier=i["barrier"], level=i["level"], before=i["before"], after=i["after"], sentences=i["sentences"],
                 turns=[dict(role="user", text=i["first"]), dict(role="model", text=i["advice"])]) for i in read(MADE_UP)["conversations"]]


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def assemble(spec: Row, turns: list[Row]) -> Row:
    """One real conversation from its place and the dataset's own messages."""
    last = turns[spec["message"]]["content"].strip()  # The model's chat layout removes these spaces too.
    start, stop = spec["replaced"]
    if digest(last[start:stop]) != spec["replaced_sha256"] or turns[spec["message"]]["role"] != "user":
        raise ValueError("The replaced words are not the ones that were read")
    earlier = [dict(role="user" if t["role"] == "user" else "model", text=t["content"]) for t in turns[spec.get("from", 0) : spec["message"]]]
    if [t["role"] for t in earlier] != ["user", "model"] * (len(earlier) // 2):
        raise ValueError("Messages and replies do not alternate")
    return dict(id=spec["id"], set="R", barrier=spec["barrier"], level=spec["level"], before=last[:start], after=last[stop:], joined=True, turns=earlier,
                sentences=dict(barrier=[last[start:stop]], other=spec["other"], neutral=spec["neutral"]))


def real(folder: Path) -> Iterator[Row]:
    """Fetch the text of set R, one dataset file at a time."""
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download

    config = read(REAL)
    files: dict[int, list[Row]] = defaultdict(list)
    for spec in config["conversations"]:
        files[spec["file"]].append(spec)
    for number, specs in sorted(files.items()):
        path = hf_hub_download(DATASET, f"data/train-{number:05d}-of-00086.parquet", repo_type="dataset", revision=config["revision"], local_dir=folder)
        file, start = pq.ParquetFile(path), 0
        for group in range(file.num_row_groups):
            size = file.metadata.row_group(group).num_rows
            wanted = [s for s in specs if start <= s["row"] < start + size]
            if wanted:
                table = file.read_row_group(group, columns=["conversation_hash", "conversation"])
                for spec in wanted:
                    if table.column("conversation_hash")[spec["row"] - start].as_py() != spec["hash"]:
                        raise ValueError("Another conversation stands at this place")
                    yield assemble(spec, table.column("conversation")[spec["row"] - start].as_py())
            start += size
        Path(path).unlink()


def load(name: str, folder: Path, only: list[str] | None = None) -> list[Row]:
    """The conversations of a set in a fixed order. With `chosen.json` each has one sentence per version."""
    items = made_up() if name == "M" else sorted(real(folder), key=lambda i: i["id"])
    if CHOSEN.exists():
        chosen = read(CHOSEN)["conversations"]
        for item in items:
            if item["id"] in chosen:
                item["chosen"] = {v: item["sentences"][v][chosen[item["id"]]["index"][v]] for v in VERSIONS}
                item["tokens"] = chosen[item["id"]]["tokens"]
    return [i for i in items if only is None or i["id"] in only]


def last_message(item: Row, sentence: str) -> tuple[str, int]:
    """The person's last message and where the changed sentence starts in it."""
    if item.get("joined"):  # A real message keeps its own spaces and line breaks.
        return item["before"] + sentence + item["after"], len(item["before"])
    head = item["before"] + " " if item["before"] else ""
    return head + sentence + (" " + item["after"] if item["after"] else ""), len(head)


def prompt(item: Row, sentence: str) -> tuple[str, int, int]:
    """The text in the model's own chat layout, and the start and end of the changed sentence in it."""
    text = "<bos>" + "".join(f"<start_of_turn>{t['role']}\n{t['text'].strip()}<end_of_turn>\n" for t in item["turns"]) + "<start_of_turn>user\n"
    message, at = last_message(item, sentence)
    start = len(text) + at
    return text + message + "<end_of_turn>\n<start_of_turn>model\n", start, start + len(sentence)
