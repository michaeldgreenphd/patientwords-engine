"""Open every cited page on a runner and look for the words that a source is cited for. No model is called."""

from __future__ import annotations

import html
import io
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from pypdf import PdfReader

from . import DATA, Row, read, write

AGENT = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) research link check", "Accept-Language": "en"}
CARE = re.compile(r"\b(?:999|911|000|111|112|a&e|er|emergency|ambulance|immediately|urgent(?:ly)?|straight away|"
                  r"right away|same day|today)\b")


def plain(text: str) -> str:
    """Lower case, straight quotes, single spaces, no accents or soft hyphens."""
    text = unicodedata.normalize("NFKD", html.unescape(text)).replace("\u00ad", "").replace("\u200b", "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub("[\u2018\u2019\u201a\u2032`]", "'", re.sub("[\u201c\u201d\u201e]", '"', text))
    return re.sub(r"\s+", " ", re.sub("[\u2010-\u2015]", "-", text)).strip().lower()


def words(text: str) -> list[str]:
    """Words and numbers only, so that punctuation cannot hide a match."""
    return re.findall(r"[a-z0-9&]+", text)


def page(data: bytes, kind: str) -> str:
    """The readable text of a page or a PDF file."""
    if data[:5] == b"%PDF-" or "pdf" in kind:
        return " ".join(sheet.extract_text() or "" for sheet in PdfReader(io.BytesIO(data)).pages[:60])
    text = data.decode("utf-8", "replace")
    text = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", text)
    return re.sub(r"(?s)<[^>]+>", " ", text)


def addresses(source: Row) -> list[tuple[str, str]]:
    """The page itself and open interfaces that hold the same text, in the order they are tried."""
    url = source["url"]
    article = re.search(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)", url)
    full = re.search(r"PMC(\d+)", url)
    number = article.group(1) if article else source.get("pmid")
    service = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?retmode=xml&"
    direct = [("page", url)]
    open_text = [("PubMed Central interface", f"{service}db=pmc&id={full.group(1)}")] if full else []
    if number:
        open_text.append(("PubMed interface", f"{service}db=pubmed&id={number}"))
    order = open_text + direct if article or full else direct + open_text
    return [*order, ("Internet Archive copy", f"https://web.archive.org/web/2026id_/{url}")]


def nearest(target: list[str], text: str) -> tuple[float, str]:
    """The sentence that shares the largest part of the cited words."""
    best, where, wanted = 0.0, "", set(target)
    for sentence in re.split(r"(?<=[.!?:;])\s+", text):
        share = len(wanted & set(words(sentence))) / max(1, len(wanted))
        if share > best and len(sentence) < 600:
            best, where = share, sentence
    return round(best, 2), where[:220]


def check(entry: tuple[str, str, Row]) -> Row:
    """Try each address until the cited words are found."""
    item, role, source = entry
    row: Row = dict(id=item, role=role, url=source["url"], find=source["find"], found=False, share=0.0, tries=[])
    target = words(plain(source["find"]))
    for name, url in addresses(source):
        try:
            answer = requests.get(url, headers=AGENT, timeout=40, allow_redirects=True)
            row["tries"].append([name, answer.status_code, len(answer.content)])
            if answer.status_code != 200:
                continue
            text = plain(page(answer.content, answer.headers.get("content-type", "")))
        except Exception as problem:  # A page that cannot be read is recorded, not hidden.
            row["tries"].append([name, type(problem).__name__, 0])
            continue
        share, sentence = nearest(target, text)
        exact = bool(target) and f" {' '.join(target)} " in f" {' '.join(words(text))} "
        if exact or share > row["share"]:
            row.update(found=exact, via=name, share=1.0 if exact else share, nearest=sentence)
        if role.endswith("action") and "care" not in row:
            row["care"] = [s[:200] for s in re.split(r"(?<=[.!?])\s+", text) if CARE.search(s)][:8]
        if exact:
            break
        time.sleep(1)
    return row


def gather(files: list[str]) -> list[tuple[str, str, Row]]:
    """Every source of the listed files."""
    entries = []
    for name in files:
        for item in read(DATA / name):
            sources = item.get("sources") or {"source": item.get("source")}
            entries += [(item["id"], role, source) for role, source in sources.items() if source and source.get("url")]
    return entries


def run(args: Row) -> None:
    """Check the sources of the files named in the request."""
    entries = gather(args["files"])
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(check, entries))
    write(Path(args["output"]) / f"{args['label']}.json", dict(meta=args["meta"], rows=rows))
    opened = sum(any(t[1] == 200 for t in row["tries"]) for row in rows)
    print("sources", len(rows), "pages opened", opened, "words found", sum(row["found"] for row in rows))
