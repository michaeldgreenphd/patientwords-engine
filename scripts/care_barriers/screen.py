"""Choose the passages that a reader should see: by words, and by meaning where the words find nothing.

A unit is one person's text (a message, a comment, a report, a quote). It gives at most one passage: the sentences around
its best matches. The word match and the meaning score decide only what is read first and what is read at all.
"""

from __future__ import annotations

import hashlib
import heapq
import re
from collections import Counter
from collections.abc import Iterable
from typing import Any

from . import Row
from .exemplars import BARRIER, OTHER
from .patterns import BLOCKED, HEALTH, SELF, SELF_HARM, YOUNG, calm, kinds, plain

MOST_SENTENCES = 400
MOST_CHARS = 900
SPLIT = re.compile(r"(?<=[.!?。！？])[\"')\]]*\s+|\n+")
EMAIL = re.compile(r"\S+@\S+\.\w+")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\s().-]?){9,14}\d(?!\w)")
LINK = re.compile(r"https?://\S+|www\.\S+", re.I)


def sentences(text: str) -> list[str]:
    out: list[str] = []
    for part in SPLIT.split(text):
        part = " ".join(part.split())
        while len(part) > 500:  # Text without full stops: cut at a comma or space.
            at = max(part.rfind(", ", 200, 480), 0) or part.rfind(" ", 200, 480)
            at = at if at > 0 else 480
            out.append(part[: at + 1].strip())
            part = part[at + 1 :].strip()
        if part:
            out.append(part)
        if len(out) >= MOST_SENTENCES:
            break
    return out


def scrub(text: str) -> str:
    return PHONE.sub("[number]", EMAIL.sub("[email]", LINK.sub("[link]", text)))


class Meaning:
    """Similarity of a sentence to the made-up barrier sentences, from a small table of word vectors (no model run)."""

    def __init__(self, name: str = "minishlab/potion-base-8M") -> None:
        from model2vec import StaticModel

        self.model = StaticModel.from_pretrained(name)
        self.barrier, self.other = self.vectors(BARRIER), self.vectors(OTHER)

    def vectors(self, texts: list[str]) -> Any:
        import numpy as np

        v = self.model.encode(texts, show_progress_bar=False)
        return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)

    def scores(self, texts: list[str]) -> list[float]:
        """Mean of the three nearest barrier sentences, less half of the nearest other sentence."""
        import numpy as np

        v = self.vectors(texts)
        near = np.sort(v @ self.barrier.T, axis=1)[:, -3:].mean(axis=1)
        return (near - 0.5 * (v @ self.other.T).max(axis=1)).tolist()


def words(sents: list[str]) -> list[tuple[int, list[str]]]:
    """For each sentence: 0 nothing, 1 reason and health words, 2 blocked care, 3 blocked care with a reason beside it."""
    low = [calm(plain(s)) for s in sents]
    reason = [kinds(s) for s in low]
    out: list[tuple[int, list[str]]] = []
    for i, text in enumerate(low):
        near = low[max(i - 1, 0) : i + 2]
        around = sorted({k for r in reason[max(i - 1, 0) : i + 2] for k in r})
        if not any(SELF.search(t) for t in near):
            out.append((0, []))
        elif BLOCKED.search(text):
            out.append((3 if reason[i] else 2, around))
        elif reason[i] and any(HEALTH.search(t) for t in near):
            out.append((1, around))
        else:
            out.append((0, []))
    return out


def window(sents: list[str], hits: list[int], most: int = MOST_CHARS) -> list[int]:
    """The sentences to show: the best hits first, then their neighbours, up to `most` characters."""
    chosen: set[int] = set()
    size = 0
    order = list(hits) + [j for h in hits for j in (h - 1, h + 1, h - 2, h + 2)]
    for i in order:
        if 0 <= i < len(sents) and i not in chosen and (size + len(sents[i]) <= most or not chosen):
            chosen.add(i)
            size += len(sents[i])
    return sorted(chosen)


class Screen:
    """Collect the candidates of one job. The counts say how much was looked at and how much was left out."""

    def __init__(self, source: str, most_words: int, most_meaning: int, floor: float = 0.42, meaning: str | None = "minishlab/potion-base-8M") -> None:
        self.source, self.most, self.floor = source, dict(words=most_words, meaning=most_meaning), floor
        self.meaning = Meaning(meaning) if meaning else None
        self.heaps: dict[str, list[tuple[float, str, Row]]] = dict(words=[], meaning=[])
        self.counts: Counter[str] = Counter()
        self.seen: set[str] = set()
        self.waiting: list[Row] = []

    def add(self, unit: Row) -> None:
        """`unit` has id, text, and optional context and meta. Units wait in a batch so that the vectors are quick."""
        self.counts["units"] += 1
        text = unit["text"] or ""
        if len(text) < 25 or not HEALTH.search(plain(text[:20000])):
            return
        self.counts["health_units"] += 1
        self.waiting.append(unit)
        if len(self.waiting) >= 2000:
            self.flush()

    def flush(self) -> None:
        batch, self.waiting = self.waiting, []
        prepared, texts = [], []
        for unit in batch:
            sents = sentences(unit["text"])
            grades = words(sents)
            ask = [i for i, s in enumerate(sents) if 20 <= len(s) and (grades[i][0] or SELF.search(plain(s)))]
            prepared.append((unit, sents, grades, ask, len(texts)))
            texts += [sents[i][:400] for i in ask]
        scores = self.meaning.scores(texts) if self.meaning and texts else [0.0] * len(texts)
        for unit, sents, grades, ask, start in prepared:
            sem = dict(zip(ask, scores[start : start + len(ask)]))
            self.one(unit, sents, grades, sem)

    def one(self, unit: Row, sents: list[str], grades: list[tuple[int, list[str]]], sem: dict[int, float]) -> None:
        if not sents:
            return
        value = {i: grades[i][0] + 2.5 * sem.get(i, 0.0) for i in range(len(sents)) if grades[i][0]}
        how = "words" if value else "meaning"
        if not value:
            value = {i: s for i, s in sem.items() if s >= self.floor}
            if not value:
                return
        hits = sorted(value, key=lambda i: -value[i])[:3]
        self.counts[f"{how}_matches"] += 1
        whole = plain(unit["text"][:20000])
        if SELF_HARM.search(whole):
            self.counts["dropped_self_harm_words"] += 1
            return
        if YOUNG.search(whole):
            self.counts["dropped_young_words"] += 1
            return
        show = window(sents, hits)
        body = " ".join(sents[i] for i in show)
        key = hashlib.sha256(re.sub(r"\W+", "", body.lower()).encode()).hexdigest()[:16]
        if key in self.seen:
            self.counts["dropped_same_text"] += 1
            return
        self.seen.add(key)
        row = dict(source=self.source, id=str(unit["id"]), how=how, score=round(value[hits[0]], 3), grade=grades[hits[0]][0], sem=round(sem.get(hits[0], 0.0), 3),
                   kinds=sorted({k for i in hits for k in grades[i][1]}), hits=[show.index(i) for i in hits if i in show],
                   sents=[scrub(sents[i]) for i in show], at=show, total=len(sents), key=key, context=scrub(unit.get("context") or "")[:600], meta=unit.get("meta") or {})
        self.counts[f"{how}_grade_{row['grade']}"] += 1
        heap = self.heaps[how]
        item = (row["score"], key, row)
        if len(heap) < self.most[how]:
            heapq.heappush(heap, item)
        elif self.most[how]:
            self.counts[f"{how}_left_out_by_limit"] += 1
            heapq.heappushpop(heap, item)

    def result(self, units: Iterable[Row] = ()) -> list[Row]:
        for unit in units:
            self.add(unit)
        self.flush()
        rows = [item[2] for heap in self.heaps.values() for item in sorted(heap, key=lambda x: (-x[0], x[1]))]
        self.counts["kept"] = len(rows)
        return rows
