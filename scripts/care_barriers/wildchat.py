"""Second pass over WildChat: by meaning, in every language.

The first pass (thread "Test next-step advice after barriers", run 51890156188) searched English conversations by words.
This pass scores every sentence of every user message that holds a health word in one of about twenty languages, with a
linear model on multilingual word vectors that was fitted on passages which readers had judged. It only chooses what is
read. Counts go into the public result; the passages go, encrypted, into the draft release, without IP hash, place or time.
"""

from __future__ import annotations

import hashlib
import heapq
import json
import os
import re
import tempfile
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import DATA, Row
from .patterns import HEALTH, SELF_HARM, YOUNG, plain
from .screen import scrub, sentences, window

DATASET, REVISION, FILES = "allenai/WildChat-4.8M", "c827c6df8fcf008219ffaffa4d1dd77491099367", 86
LONGEST = 4000
HEAD = DATA / "head.json"
FIELDS = ("role", "content")
OTHER_HEALTH = re.compile("|".join((
    "医生|醫生|医院|醫院|看病|吃药|药物|治疗|治療|手术|手術|医保|牙医|牙齿|心理咨询|挂号|诊断|病人|患者|体检",  # Chinese
    "врач|доктор|больниц|поликлин|лекарств|лечени|операци|стоматолог|психотерап|психиатр|психолог|таблетк|лікар|ліки|лікарн",  # Russian, Ukrainian
    r"m[eé]dic|doctor|hospital|tratamiento|cirug[ií]a|cl[ií]nica|dentista|psic[oó]log|psiquiatr|receta|medicina|enfermer|seguro de salud",  # Spanish
    r"m[eé]decin|docteur|h[oô]pital|traitement|chirurgi|dentiste|psychologue|psychiatre|m[eé]dicament|ordonnance|s[eé]curit[eé] sociale",  # French
    r"rem[eé]dio|consulta|cirurgia|tratamento|plano de sa[uú]de|posto de sa[uú]de|psic[oó]log",  # Portuguese
    r"\barzt|[aä]rzt|krankenhaus|behandlung|medikament|zahnarzt|therapie|klinik|krankenkasse|\bpraxis\b",  # German
    r"\bmedico|ospedale|\bcure\b|terapia|farmac|dentista|psicolog",  # Italian
    r"doktor|hastane|tedavi|ila[cç]|ameliyat|di[sş][cç]i|psikolog|randevu",  # Turkish
    "طبيب|دكتور|مستشفى|علاج|دواء|عملية|عيادة|أدوية|پزشک|دکتر|بیمارستان|دارو|درمان",  # Arabic, Persian
    r"bác s[iĩ]|bệnh viện|thuốc|điều trị|phẫu thuật|khám bệnh",  # Vietnamese
    r"\bdokter|rumah sakit|\bobat|pengobatan|operasi|klinik|berobat|bpjs|ziekenhuis|huisarts|tandarts|medicijn",  # Indonesian, Dutch
    "의사|병원|치료|수술|약을|진료|치과|상담",  # Korean
    "医者|病院|治療|手術|薬|受診|歯医者|診察",  # Japanese
    r"lekarz|szpital|leczeni|\blek[iu]\b|dentyst|psycholog|przychodni",  # Polish
    "डॉक्टर|अस्पताल|इलाज|दवा",  # Hindi
)), re.I)
SPLIT = re.compile(r"(?<=[。！？])")


class Head:
    """A logistic score of one sentence, from the vectors named in the file."""

    def __init__(self) -> None:
        import numpy as np
        from model2vec import StaticModel

        saved = json.loads(HEAD.read_text())
        self.weights, self.bias = np.array(saved["weights"], dtype="float32"), float(saved["bias"])
        self.model = StaticModel.from_pretrained(saved["model"], quantize_to="int8", force_download=False)

    def scores(self, texts: list[str]) -> list[float]:
        import numpy as np

        v = self.model.encode([t.lower() for t in texts], show_progress_bar=False).astype("float32")
        v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
        return (v @ self.weights + self.bias).tolist()


def split(text: str) -> list[str]:
    return [p.strip() for s in sentences(text) for p in SPLIT.split(s) if p.strip()]


def one(numbers: list[int], args: Row, stop: float) -> tuple[Row, list[Row], list[int]]:
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download

    head, counts, done = Head(), Counter(), []
    heaps: dict[str, list[tuple[float, str, Row]]] = dict(english=[], other=[])
    seen: set[str] = set()
    most = args.get("most", 1200)

    def flush(waiting: list[Row]) -> None:
        texts = [s[:400] for w in waiting for s in w["sents"]]
        scores = head.scores(texts) if texts else []
        at = 0
        for w in waiting:
            own = scores[at : at + len(w["sents"])]
            at += len(own)
            best = max(own)
            heap = heaps["english" if w["meta"]["language"] == "English" else "other"]
            if len(heap) >= most and best <= heap[0][0]:
                continue
            whole = plain(w["text"])
            if SELF_HARM.search(whole) or YOUNG.search(whole):
                counts["dropped_self_harm_or_young_words"] += 1
                continue
            order = sorted(range(len(own)), key=lambda i: -own[i])[:2]
            show = window(w["sents"], order)
            key = hashlib.sha256(re.sub(r"\W+", "", " ".join(w["sents"][i] for i in show).lower()).encode()).hexdigest()[:16]
            if key in seen:
                counts["dropped_same_text"] += 1
                continue
            seen.add(key)
            row = dict(source="wildchat", id=w["id"], how="meaning2", score=round(best, 3), grade=0, sem=round(best, 3), kinds=[], hits=[show.index(i) for i in order if i in show],
                       sents=[scrub(w["sents"][i]) for i in show], at=show, total=len(own), key=key, context=w["context"], meta=w["meta"])
            (heapq.heappush if len(heap) < most else heapq.heappushpop)(heap, (best, key, row))

    for number in numbers:
        if time.time() > stop:
            break
        folder = tempfile.mkdtemp()
        try:
            path = Path(hf_hub_download(DATASET, f"data/train-{number:05d}-of-{FILES:05d}.parquet", repo_type="dataset", revision=REVISION, local_dir=folder))
            book = pq.ParquetFile(path)
            names = [n for n in (book.schema.column(i).path for i in range(len(book.schema)))
                     if n in ("conversation_hash", "language", "hashed_ip") or n.startswith("conversation.") and n.split(".")[-1] in FIELDS]
            start, waiting = 0, []
            for group in range(book.num_row_groups):
                table = book.read_row_group(group, columns=names)
                for offset, (language, digest, person, turns) in enumerate(zip(*(table.column(c).to_pylist() for c in ("language", "conversation_hash", "hashed_ip", "conversation")))):
                    counts["conversations"] += 1
                    counts["english" if language == "English" else "other_languages"] += 1
                    gate = HEALTH if language == "English" else OTHER_HEALTH
                    before, first = "", ""
                    for i, turn in enumerate(turns):
                        text = turn["content"] or ""
                        if turn["role"] != "user":
                            before = text
                            continue
                        if 15 <= len(text) <= LONGEST and (gate.search(text) or gate is OTHER_HEALTH and HEALTH.search(text)):
                            counts["messages_with_health_words"] += 1
                            sents = [s for s in split(text) if len(s) >= 6][:60]
                            if sents:
                                context = (f"Earlier user message: {' '.join(scrub(first).split())[:200]} " if first else "") + (
                                    f"Assistant reply just before: {' '.join(scrub(before).split())[-480:]}" if before else "")
                                waiting.append(dict(id=digest, text=text, sents=sents, context=context, meta=dict(
                                    file=number, row=start + offset, turn=i, language=language, stage="later" if first else "first",
                                    person=hashlib.sha256(f"barrier-next-step:{person}".encode()).hexdigest()[:12])))
                        first = first or text
                    if len(waiting) >= 3000:
                        flush(waiting)
                        waiting = []
                start += table.num_rows
            flush(waiting)
            path.unlink()
            done.append(number)
        except Exception as error:
            counts[f"failed_{type(error).__name__}"] += 1
    return dict(counts), [r for heap in heaps.values() for _, _, r in sorted(heap, key=lambda x: (-x[0], x[1]))], done


def run(args: Row) -> tuple[Row, list[Row]]:
    stop = float(os.environ["STOP_AT"]) - 120
    part, parts = args["part"]
    numbers = list(range(FILES))[part::parts][: args.get("files")]
    Head()  # Downloads the vectors once, before the workers start.
    workers = min(args.get("workers", 4), len(numbers))
    counts: Counter[str] = Counter()
    rows: list[Row] = []
    done: list[int] = []
    with ProcessPoolExecutor(workers) as pool:
        for c, r, d in pool.map(one, [numbers[i::workers] for i in range(workers)], [args] * workers, [stop] * workers):
            counts.update(c)
            rows += r
            done += d
    print(json.dumps(dict(files=len(numbers), files_read=len(done), **counts)), flush=True)
    return dict(source="wildchat", dataset=DATASET, revision=REVISION, files_asked=numbers, files_read=sorted(done), counts=dict(counts)), rows
