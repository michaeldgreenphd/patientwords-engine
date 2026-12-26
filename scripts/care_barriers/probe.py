"""Look at public addresses without reading people's text: status, size and, for lists, file names."""

from __future__ import annotations

import json
import re
import urllib.request
from typing import Any

from . import Row

AGENT = {"User-Agent": "care-barriers-research/1.0"}


def head(url: str) -> Row:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=AGENT), timeout=60) as r:
            return dict(url=url, status=r.status, size=r.headers.get("Content-Length"), modified=r.headers.get("Last-Modified"), final=r.url)
    except Exception as error:
        return dict(url=url, error=type(error).__name__, code=getattr(error, "code", None))


def page(url: str, pattern: str | None) -> Row:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as r:
            text = r.read(8_000_000).decode("utf-8", "replace")
        return dict(url=url, found=sorted(set(re.findall(pattern, text)))[:400] if pattern else text[:6000])
    except Exception as error:
        return dict(url=url, error=type(error).__name__, code=getattr(error, "code", None))


def dataset(name: str) -> Row:
    from huggingface_hub import HfApi

    try:
        info = HfApi().dataset_info(name, files_metadata=True)
        card: Any = info.card_data.to_dict() if info.card_data else {}
        return dict(name=name, sha=info.sha, gated=info.gated, license=card.get("license"), files=[[s.rfilename, s.size] for s in info.siblings][:400])
    except Exception as error:
        return dict(name=name, error=type(error).__name__)


def run(args: Row) -> tuple[Row, list[Row]]:
    out = dict(heads=[head(u) for u in args.get("heads", [])], pages=[page(*p) for p in args.get("pages", [])], datasets=[dataset(d) for d in args.get("datasets", [])])
    print(json.dumps({k: len(v) for k, v in out.items()}))
    return out, []
