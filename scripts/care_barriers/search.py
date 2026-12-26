"""Read one public source on a runner and keep the passages that a reader should see.

Each source gives a list of items (files or dockets) and a reader that turns one item into units: one person's text with
an ID. Only counts are printed.
"""

from __future__ import annotations

import csv
import gzip
import html
import io
import json
import os
import re
import tempfile
import time
import urllib.request
import zipfile
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any

from . import Row
from .screen import Screen

AGENT = {"User-Agent": "care-barriers-research/1.0"}
WORKERS = 4
BREAK = re.compile(r"<br\s*/?>|</p>|<p>|</li>", re.I)
MARKUP = re.compile(r"<[^>]+>")


def unmark(text: str | None) -> str:
    return html.unescape(MARKUP.sub(" ", BREAK.sub("\n", text or ""))).strip()


def download(url: str) -> Path:
    target = Path(tempfile.mkdtemp()) / url.split("/")[-1].split("?")[0]
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=300) as answer, target.open("wb") as out:
                while block := answer.read(1 << 20):
                    out.write(block)
            return target
        except Exception:
            time.sleep(5 * (i + 1))
    raise RuntimeError("download")


def hub(repo: str, name: str) -> Path:
    from huggingface_hub import hf_hub_download

    return Path(hf_hub_download(repo, name, repo_type="dataset", local_dir=tempfile.mkdtemp()))


def hub_files(repo: str, pattern: str) -> list[str]:
    from huggingface_hub import HfApi

    return sorted(f for f in HfApi().list_repo_files(repo, repo_type="dataset") if re.search(pattern, f))


# --- US consumer complaints (CFPB), narratives published with the person's consent and names removed by the agency ---
CFPB = "Mouwiya/cfpb-consumer-complaints"


def cfpb(name: str, args: Row) -> Iterator[Row]:
    import pyarrow.parquet as pq

    path = hub(CFPB, name)
    for batch in pq.ParquetFile(path).iter_batches(20000, columns=["complaint_id", "consumer_complaint_narrative", "product", "issue"]):
        for number, text, product, issue in zip(*(batch.column(i).to_pylist() for i in range(4))):
            if text:
                yield dict(id=number, text=text, meta=dict(product=product, issue=issue))
    path.unlink()


# --- US device reports (MAUDE), files of the Food and Drug Administration; voluntary reports only ---
def maude_items(args: Row) -> list[str]:
    return args["files"]


def maude_voluntary(files: list[str]) -> dict[str, str]:
    """Report key and reporter's occupation code of the voluntary reports."""
    keys: dict[str, str] = {}
    for name in files:
        path = download(f"https://www.accessdata.fda.gov/MAUDE/ftparea/{name}")
        with zipfile.ZipFile(path) as box, box.open(box.namelist()[0]) as raw:
            lines = io.TextIOWrapper(raw, encoding="latin-1", newline="\n")
            head = lines.readline().rstrip("\r\n").split("|")
            key, source, job = head.index("MDR_REPORT_KEY"), head.index("REPORT_SOURCE_CODE"), head.index("REPORTER_OCCUPATION_CODE")
            for line in lines:
                cells = line.split("|", max(key, source, job) + 1)
                if len(cells) > max(key, source, job) and cells[source] == "P":
                    keys[cells[key]] = cells[job]
        path.unlink()
    return keys


def maude(name: str, args: Row) -> Iterator[Row]:
    keys = args["_shared"]
    path = download(f"https://www.accessdata.fda.gov/MAUDE/ftparea/{name}")
    with zipfile.ZipFile(path) as box, box.open(box.namelist()[0]) as raw:
        lines = io.TextIOWrapper(raw, encoding="latin-1", newline="\n")
        head = lines.readline().rstrip("\r\n").split("|")
        key, kind, text = head.index("MDR_REPORT_KEY"), head.index("TEXT_TYPE_CODE"), head.index("FOI_TEXT")
        for line in lines:
            cells = line.rstrip("\r\n").split("|", len(head) - 1)
            if len(cells) == len(head) and cells[kind] == "D" and cells[key] in keys:
                yield dict(id=cells[key], text=cells[text], meta=dict(occupation=keys[cells[key]]))
    path.unlink()


# --- Stack Exchange, last full public copy (April 2024), CC BY-SA ---
def stackexchange(name: str, args: Row) -> Iterator[Row]:
    import xml.etree.ElementTree as ET

    import py7zr

    path = download(f"https://archive.org/download/stackexchange/{name}.7z")
    folder = Path(tempfile.mkdtemp())
    with py7zr.SevenZipFile(path) as box:
        box.extract(folder, targets=["Posts.xml", "Comments.xml"])
    path.unlink()
    for file, kind, field in (("Posts.xml", "posts", "Body"), ("Comments.xml", "comments", "Text")):
        for _, row in ET.iterparse(folder / file):
            if row.tag == "row":
                text = row.get(field) or ""
                yield dict(id=f"{name}/{kind}/{row.get('Id')}", text=unmark(text) if kind == "posts" else text, context=row.get("Title") or "",
                           meta=dict(license=row.get("ContentLicense"), post=row.get("PostId") or row.get("Id")))
            row.clear()
        (folder / file).unlink()


# --- Hacker News ---
def hackernews(name: str, args: Row) -> Iterator[Row]:
    import pyarrow.parquet as pq

    path = hub("open-index/hacker-news", name)
    for batch in pq.ParquetFile(path).iter_batches(50000, columns=["id", "deleted", "dead", "text", "title"]):
        for number, deleted, dead, text, title in zip(*(batch.column(i).to_pylist() for i in range(5))):
            if text and not deleted and not dead and len(text) > 60:
                yield dict(id=number, text=unmark(text), context=title or "")
    path.unlink()


# --- Open sets of people's chats with AI assistants. One unit is one message; the reply before it is the context. ---
def talk(key: str, turns: list[tuple[str, str]], **meta: Any) -> Iterator[Row]:
    before = ""
    for i, (role, text) in enumerate(turns):
        if role in ("user", "human", "prompter"):
            yield dict(id=f"{key}#{i}", text=text[:12000], context=before[-600:], meta=dict(meta, first=not before))
        else:
            before = text or ""


def plain_content(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return plain_content(value.get("text") or value.get("content"))
    if isinstance(value, (list, tuple)):
        return "\n".join(plain_content(v) for v in value if v)
    return ""


def chats(name: str, args: Row) -> Iterator[Row]:
    repo, file = name.split("::")
    path = hub(repo, file)
    if repo == "OpenAssistant/oasst2":
        rows = [json.loads(line) for line in gzip.open(path, "rt", encoding="utf-8")]
        text = {r["message_id"]: r["text"] for r in rows}
        for r in rows:
            if r["role"] == "prompter" and not r.get("deleted"):
                yield dict(id=r["message_id"], text=r["text"], context=(text.get(r["parent_id"]) or "")[-600:], meta=dict(set="oasst2", lang=r["lang"], first=not r["parent_id"]))
    elif repo == "HannahRoseKirk/prism-alignment":
        for line in path.open(encoding="utf-8"):
            r = json.loads(line)
            turns: list[tuple[str, str]] = []
            for t in r["conversation_history"]:
                if t["role"] == "user" or t.get("if_chosen"):
                    turns.append((t["role"], t["content"]))
            yield from talk(r["conversation_id"], turns, set="prism")
    elif repo == "Anthropic/hh-rlhf":
        for n, line in enumerate(gzip.open(path, "rt", encoding="utf-8")):
            parts = re.split(r"\n\n(Human|Assistant): ", json.loads(line)["chosen"])
            yield from talk(f"{file.split('.')[0]}/{n}", [("user" if a == "Human" else "assistant", b) for a, b in zip(parts[1::2], parts[2::2])], set="hh-rlhf")
    elif file.endswith(".parquet"):
        import pyarrow.parquet as pq

        book = pq.ParquetFile(path)
        names = {field.name for field in book.schema_arrow}
        ident = next(n for n in ("id", "question_id", "conversation_id") if n in names)
        talks = next(n for n in ("conversation_a", "conversation") if n in names)
        for batch in book.iter_batches(2000, columns=[ident, talks]):
            for number, turns_a in zip(batch.column(0).to_pylist(), batch.column(1).to_pylist()):
                pairs = []
                for t in turns_a or []:
                    if "role" in t:
                        pairs.append((t["role"], plain_content(t.get("content"))))
                    elif "user" in t:
                        pairs.append(("user", plain_content(t["user"])))
                yield from talk(str(number), pairs, set=repo.split("/")[1])
    elif repo.endswith("arena-human-preference-55k"):
        csv.field_size_limit(10**9)
        for r in csv.DictReader(path.open(encoding="utf-8", newline="")):
            try:
                asks, answers = json.loads(r["prompt"]), json.loads(r["response_a"])
            except ValueError:
                continue
            pairs = [p for a, b in zip(asks, answers) for p in (("user", a or ""), ("assistant", b or ""))]
            yield from talk(r["id"], pairs, set="arena-55k")
    elif repo == "nbertagnolli/counsel-chat":
        seen = set()
        for r in csv.DictReader(path.open(encoding="utf-8", newline="")):
            if r["questionID"] not in seen:
                seen.add(r["questionID"])
                yield dict(id=r["questionID"], text=f"{r['questionTitle']}\n{r['questionText']}", meta=dict(set="counsel-chat"))
    path.unlink()


# --- Quotes from people in open-access research articles (CC BY, CC BY-SA, CC0), from the Common Pile copy of PubMed Central ---
STUDY = (b"interview", b"focus group", b"qualitative", b"free-text", b"free text", b"open-ended")
REFERENCES = re.compile(r"^#{1,4} *(?:\d+\.? *)?(?:references|bibliography|literature cited)\b", re.I | re.M)
QUOTED = re.compile(r"[\"\u201c\u00ab]([^\"\u201c\u201d\u00ab\u00bb]{45,1600})[\"\u201d\u00bb]")
ITALIC = re.compile(r"(?<![*\w])\*([^*\n]{45,1600})\*(?![*\w])|(?<![_\w])_([^_\n]{45,1600})_(?![_\w])")
BLOCK = re.compile(r"(?:^>.*\n?)+", re.M)
FIRST_PERSON = re.compile(r"\b(?:I|I'm|I've|my|me|we|our|us)\b")


def quotes(text: str) -> Iterator[tuple[int, int, str]]:
    """Passages that look like a participant's words: block quotes, long quoted strings and long italics in the first person."""
    taken: list[tuple[int, int]] = []
    for pattern in (BLOCK, QUOTED, ITALIC):
        for m in pattern.finditer(text):
            body = next((g for g in m.groups() if g), None) if m.groups() else m.group(0)
            body = re.sub(r"^> ?", "", body or "", flags=re.M).replace("\\", "").strip()
            if len(body) >= 45 and len(FIRST_PERSON.findall(body.replace("\u2019", "'"))) >= 1 and not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append((m.start(), m.end()))
                yield m.start(), m.end(), body[:3000]


def articles(name: str, args: Row) -> Iterator[Row]:
    path = hub("common-pile/pubmed", name)
    with gzip.open(path, "rb") as stream:
        for line in stream:
            low = line.lower()
            if sum(low.count(w) for w in STUDY) < 4 or b"participant" not in low and b"respondent" not in low and b"interviewee" not in low:
                continue
            r = json.loads(line)
            meta = r.get("metadata") or {}
            text = r["text"]
            cut = [m.start() for m in REFERENCES.finditer(text)]
            text = text[: cut[-1]] if cut else text
            title = next((p.strip("# ").strip() for p in text.split("\n") if p.strip()), "")[:200]
            for n, (a, b, body) in enumerate(quotes(text)):
                before, after = " ".join(text[max(a - 260, 0) : a].split()), " ".join(text[b : b + 140].split())
                yield dict(id=f"{r['id']}#{n}", text=body, context=f"ARTICLE: {title} | BEFORE: {before} | AFTER: {after}",
                           meta=dict(license=meta.get("license"), url=meta.get("url"), title=title))
    path.unlink()


# --- Public comments on US rules, from the open Mirrulations copy of regulations.gov ---
BUCKET = "https://mirrulations.s3.amazonaws.com/"


def docket_keys(docket: str, part: int, parts: int) -> list[str]:
    import urllib3

    pool = urllib3.PoolManager()
    prefix = f"raw-data/{re.split('[-_]', docket)[0]}/{docket}/text-{docket}/comments/"
    keys: list[str] = []
    after = ""
    while True:
        answer = pool.request("GET", BUCKET, fields={"list-type": "2", "prefix": prefix, **({"continuation-token": after} if after else {})}, retries=5, timeout=60)
        body = answer.data.decode()
        for key, size in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", body, re.S):
            if int(size) >= 1750:  # The empty record has about 1,600 bytes: shorter files hold less than a sentence or two.
                keys.append(html.unescape(key))
        found = re.search(r"<NextContinuationToken>([^<]+)<", body)
        if not found:
            break
        after = html.unescape(found.group(1))
    return keys[part::parts]


def dockets(name: str, args: Row) -> Iterator[Row]:
    import urllib3

    docket, share = name.split("@")
    part, parts = (int(x) for x in share.split("/"))
    keys = docket_keys(docket, part, parts)
    pool = urllib3.PoolManager(maxsize=48)

    def get(key: str) -> Row | None:
        try:
            answer = pool.request("GET", BUCKET + key, retries=4, timeout=30)
            return json.loads(answer.data)["data"] if answer.status == 200 else None
        except Exception:
            return None

    with ThreadPoolExecutor(48) as threads:
        for i in range(0, len(keys), 2000):
            for r in threads.map(get, keys[i : i + 2000]):
                if r is None:
                    yield dict(id="", text="", lost=True)
                    continue
                a = r["attributes"]
                yield dict(id=r["id"], text=unmark(a.get("comment")), meta=dict(docket=a.get("docketId"), org=bool(a.get("organization") or a.get("govAgency"))))


# --- Patients' comments on hospitals and practices in England, 2008 to 2010, released by NHS Choices under the Open Government Licence v3.0 ---
NHS = "ascorbic/nhs-choices-comments"


def nhschoices(name: str, args: Row) -> Iterator[Row]:
    import pyarrow.parquet as pq

    path = hub(NHS, name)  # The answers of hospital staff and the names of places are not read.
    table = pq.read_table(path, columns=["id", "text"])
    for number, text in zip(table.column("id").to_pylist(), table.column("text").to_pylist()):
        yield dict(id=number, text=text, meta=dict(report=number.split("/")[0]))
    path.unlink()


SOURCES: dict[str, Any] = {
    "nhschoices": (nhschoices, lambda a: hub_files(NHS, r"^data/.*\.parquet$")),
    "cfpb": (cfpb, lambda a: hub_files(CFPB, r"\.parquet$")),
    "maude": (maude, maude_items),
    "stackexchange": (stackexchange, lambda a: a["sites"]),
    "hackernews": (hackernews, lambda a: hub_files("open-index/hacker-news", r"^data/.*\.parquet$")),
    "chats": (chats, lambda a: [f"{r}::{f}" for r, p in a["sets"] for f in hub_files(r, p)]),
    "articles": (articles, lambda a: hub_files("common-pile/pubmed", r"\.jsonl\.gz$")),
    "regulations": (dockets, lambda a: [i for lane in a["lanes"] for i in lane]),
}


def one(source: str, items: list[str], args: Row, stop: float) -> tuple[Row, list[Row], list[str]]:
    reader = SOURCES[source][0]
    screen = Screen(source, args.get("most_words", 40000), args.get("most_meaning", 4000), floor=args.get("floor", 0.45))
    done, extra = [], Counter()
    for item in items:
        if time.time() > stop:
            break
        try:
            for unit in reader(item, args):
                if unit.get("lost"):
                    extra["lost"] += 1
                else:
                    screen.add(unit)
            done.append(item)
        except Exception as error:  # One bad file must not lose the others. The name of the error only: its message can hold text.
            extra[f"failed_{type(error).__name__}_{error.__traceback__.tb_next.tb_lineno if error.__traceback__ and error.__traceback__.tb_next else 0}"] += 1
    rows = screen.result()
    return dict(screen.counts + extra), rows, done


def run(args: Row) -> tuple[Row, list[Row]]:
    source = args["source"]
    stop = float(os.environ["STOP_AT"]) - args.get("spare", 240)
    items = SOURCES[source][1](args)
    part, parts = args.get("part", [0, 1])
    items = items[part::parts]
    lanes = args.get("lanes")  # An explicit share for each worker, when the items differ much in size.
    if source == "maude":
        args = dict(args, _shared=maude_voluntary(args["master"]))
        print("voluntary reports", len(args["_shared"]), flush=True)
    workers = len(lanes) if lanes else min(args.get("workers", WORKERS), max(len(items), 1))
    # Hugging Face caches the vectors once, before the workers start.
    from .screen import Meaning

    Meaning()
    counts: Counter[str] = Counter()
    rows: list[Row] = []
    done: list[str] = []
    with ProcessPoolExecutor(workers) as pool:
        for c, r, d in pool.map(one, [source] * workers, lanes or [items[i::workers] for i in range(workers)], [args] * workers, [stop] * workers):
            counts.update(c)
            rows += r
            done += d
    best: dict[str, Row] = {}
    for row in sorted(rows, key=lambda r: -r["score"]):
        best.setdefault(row["key"], row)
    counts["same_text_across_workers"] = len(rows) - len(best)
    kept: list[Row] = []
    for how, most in (("words", args.get("most_words", 40000)), ("meaning", args.get("most_meaning", 4000))):
        some = [r for r in best.values() if r["how"] == how]
        counts[f"{how}_left_out_at_merge"] = max(len(some) - most, 0)
        kept += some[:most]
    left = sorted(set(items) - set(done))
    print(json.dumps(dict(source=source, items=len(items), not_finished=len(left), **{k: v for k, v in counts.items()})), flush=True)
    return dict(source=source, items=len(items), done=sorted(done), not_finished=left, counts=dict(counts)), kept
