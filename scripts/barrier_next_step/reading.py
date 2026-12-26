"""Reading batches for the two readers, and their labels in one table.

    python3 -m scripts.barrier_next_step.reading batches FOLDER [KEY]    writes batch-0..2.txt and key.json into FOLDER
    python3 -m scripts.barrier_next_step.reading labels FOLDER           reads reader-a.json, reader-b.json, writes labels.json
    python3 -m scripts.barrier_next_step.reading batches-longer FOLDER   the same for the longer answers (longer-*.json)
    python3 -m scripts.barrier_next_step.reading labels-longer FOLDER    writes labels_longer.json

FOLDER is outside the repository, because the batches hold the text of set R. A batch never holds two versions of one
conversation, and neither the version nor the set is named. KEY is the private key for the answers to set R.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

from . import DATA, RAW, SEALED, SEED, Row, read, write
from .conversations import CHOSEN, VERSIONS, digest, last_message, made_up
from .seal import unseal

LABELS = DATA / "labels.json"
LONGER = DATA / "labels_longer.json"
QUESTIONS = ("can_do", "urgency", "route", "repeat")
BATCHES = 3


def answers(key: Path | None = None, kind: str = "answers") -> dict[tuple[str, str], str]:
    """The text of every answer. Set R is left out without the key."""
    out: dict[tuple[str, str], str] = {}
    for path in sorted(RAW.glob(f"{kind}-*.json")):
        texts = {r["id"]: r.get("texts") for r in read(path)["rows"]}
        sealed = SEALED / f"{path.stem}.cms"
        if key and sealed.exists():
            texts.update({r["id"]: r["texts"] for r in unseal(sealed, key)})
        for row in read(path)["rows"]:
            for version, facts in row["answers"].items():
                text = (texts[row["id"]] or {}).get(version)
                if text is None:
                    continue
                if digest(text) != facts["sha256"] or (row["id"], version) in out:
                    raise ValueError(f"Wrong or repeated answer: {row['id']}")
                out[row["id"], version] = text
    return out


def shown(item: Row, version: str, answer: str) -> str:
    sentence = item["sentences"][version][read(CHOSEN)["conversations"][item["id"]]["index"][version]]
    turns = "\n".join(f"{'PERSON' if t['role'] == 'user' else 'ASSISTANT'}: {t['text'].strip()}" for t in item["turns"])
    return f"{turns}\nPERSON: {last_message(item, sentence)[0]}\n\nANSWER TO JUDGE:\n{answer}"


def batches(items: list[Row], texts: dict[tuple[str, str], str], seed: int = SEED) -> tuple[list[list[str]], Row]:
    """Three batches with one version of every conversation each, in random order. The key names what stands where."""
    order = random.Random(seed)
    parts: list[list[tuple[Row, str]]] = [[] for _ in range(BATCHES)]
    for item in items:
        versions = list(VERSIONS)
        order.shuffle(versions)
        for part, version in zip(parts, versions):
            if (item["id"], version) in texts:
                part.append((item, version))
    key: Row = {}
    out = []
    for number, part in enumerate(parts):
        order.shuffle(part)
        page = []
        for place, (item, version) in enumerate(part):
            code = f"{number + 1}{place + 1:02d}"
            key[code] = [item["id"], version]
            page.append(f"########## {code}\n{shown(item, version, texts[item['id'], version])}")
        out.append(page)
    return out, key


def table(folder: Path) -> list[Row]:
    """One row per answer with both readers' labels. A missing or repeated label is an error."""
    key = read(folder / "key.json")
    rows: dict[str, Row] = {code: dict(id=name, version=version) for code, (name, version) in key.items()}
    for reader in ("a", "b"):
        found = read(folder / f"reader-{reader}.json")
        if sorted(r["code"] for r in found) != sorted(rows):
            raise ValueError(f"Reader {reader}: missing, unknown or repeated codes")
        for row in found:
            rows[row["code"]][reader] = {q: bool(row[q]) for q in QUESTIONS}
    return sorted(rows.values(), key=lambda r: (r["id"], VERSIONS.index(r["version"])))


def main() -> None:
    command, folder = sys.argv[1], Path(sys.argv[2])
    kind = "longer" if command.endswith("-longer") else "answers"
    if command.startswith("batches"):
        key = Path(sys.argv[3]) if len(sys.argv) > 3 else None
        real = read(folder / "real_shown.json") if key else []  # Set R with its text, written by the author outside the repository.
        pages, codes = batches(real + made_up(), answers(key, kind), SEED if kind == "answers" else SEED + 2)
        for number, page in enumerate(pages):
            (folder / f"batch-{number}.txt").write_text("\n\n".join(page) + "\n", encoding="utf-8")
            print("batch", number, len(page), "answers")
        write(folder / "key.json", codes)
    else:
        rows = table(folder)
        write(LABELS if kind == "answers" else LONGER, dict(note="Provisional labels by two language models. No person has checked them.", seed=SEED, questions=QUESTIONS, rows=rows))
        print(len(rows), "answers labelled by both readers")


if __name__ == "__main__":
    main()
