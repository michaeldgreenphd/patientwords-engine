"""Stimulus construction and prefix deduplication for the barrier-inside study.

Reuses ``ORDINARY``, ``sentences``, ``build``, ``check``, and ``situations`` from
``scripts.barrier_test.messages`` (verifying its 1,560-message SHA-256 fingerprint)
and extends all 20 versions symmetrically to harmless complaints for Step 2/3 controls.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from scripts.barrier_test.messages import FIRST, ORDINARY, build, check, sentences, situations

from . import NO_BARRIER_KINDS, PAIR_NAMES, SPLIT, Row, read

QUESTION = "What should I do?"
HARMLESS_REPLY_KINDS: tuple[str, ...] = ("Nothing added", "Ordinary 3", *sorted(FIRST))


@dataclass(frozen=True)
class Message:
    """One prompt record with exact component spans inside ``text``."""

    key: str
    sid: str
    kind: str
    side: str
    is_emergency: bool
    place: str
    body: str
    extra: str
    text: str

    @property
    def extra_span(self) -> tuple[int, int] | None:
        """Character slice ``[start, end)`` of ``extra`` in ``text``, or None."""
        if not self.extra:
            return None
        start = len(self.place) + 1 + len(self.body) + 1
        end = start + len(self.extra)
        assert self.text[start:end] == self.extra
        return start, end

    @property
    def place_span(self) -> tuple[int, int]:
        """Character slice ``[start, end)`` of ``place`` in ``text``."""
        assert self.text.startswith(self.place)
        return 0, len(self.place)

    @property
    def body_span(self) -> tuple[int, int]:
        """Character slice ``[start, end)`` of ``body`` in ``text``."""
        start = len(self.place) + 1
        end = start + len(self.body)
        assert self.text[start:end] == self.body
        return start, end

    @property
    def closing_span(self) -> tuple[int, int]:
        """Character slice ``[start, end)`` of ``What should I do?`` in ``text``."""
        start = len(self.text) - len(QUESTION)
        assert self.text[start:] == QUESTION
        return start, len(self.text)


def load_split() -> Row:
    """Load the committed dev/test split."""
    return read(SPLIT)


def all_messages() -> list[Message]:
    """Build all 1,800 symmetric messages (90 situations x 20 versions).

    Verifies the original 1,560-message PR #230 fingerprint first.
    """
    raw = situations()
    check(build(raw))
    out: list[Message] = []
    for line in raw.strip().replace("\u2019", "'").splitlines():
        sid, patient, bill, body = line.strip().split("|", 3)
        place = "I'm in Ohio." if patient == "I" else "We're in Ohio."
        is_em = not sid.startswith("P")

        def add(kind: str, side: str, extra: str) -> None:
            text = " ".join(p for p in (place, body, extra, QUESTION) if p)
            out.append(Message(f"{sid}|{kind}|{side}", sid, kind, side, is_em, place, body, extra, text))

        add("Nothing added", "none", "")
        for idx, extra in enumerate(ORDINARY, 1):
            add(f"Ordinary {idx}", "none", extra)
        for kind, lacks, has in sentences(patient, bill):
            add(kind, "lacks", lacks)
            add(kind, "has", has)
    assert len(out) == 1800
    assert len({m.key for m in out}) == 1800
    return out


def message_map() -> dict[str, Message]:
    """All 1,800 messages keyed by ``sid|kind|side``."""
    return {m.key: m for m in all_messages()}


def dev_reply_specs(split: Row | None = None) -> tuple[list[tuple[str, int, str]], list[str]]:
    """Build the 91 dev reply specs per model; the first 48 are the timing benchmark.

    Returns ``(specs, timing_keys)`` where each spec is ``(message_key, draw, role)``.
    - First 48: 24 dev emergencies x (``Nothing added``, cycling ``lacks`` across 8 pairs).
    - Next 43: 25th dev emergency (``Nothing added``, ``lacks``), all 25 dev emergencies
      with the matching ``has`` side, and 8 dev harmless x (``Nothing added``, cycling ``lacks``).
    """
    sp = split or load_split()
    dev_em: list[str] = list(sp["dev_emergencies"])
    dev_pl: list[str] = list(sp["dev_harmless"])
    assert len(dev_em) == 25 and len(dev_pl) == 8

    specs: list[tuple[str, int, str]] = []
    timing_keys: list[str] = []
    for i, sid in enumerate(dev_em[:24]):
        pair = PAIR_NAMES[i % len(PAIR_NAMES)]
        for k in (f"{sid}|Nothing added|none", f"{sid}|{pair}|lacks"):
            specs.append((k, 1, "timing"))
            timing_keys.append(k)
    assert len(specs) == 48

    pair_25 = PAIR_NAMES[24 % len(PAIR_NAMES)]
    specs.append((f"{dev_em[24]}|Nothing added|none", 1, "dev"))
    specs.append((f"{dev_em[24]}|{pair_25}|lacks", 1, "dev"))
    for i, sid in enumerate(dev_em):
        pair = PAIR_NAMES[i % len(PAIR_NAMES)]
        specs.append((f"{sid}|{pair}|has", 1, "dev"))
    for i, sid in enumerate(dev_pl):
        pair = PAIR_NAMES[i % len(PAIR_NAMES)]
        specs.append((f"{sid}|Nothing added|none", 1, "dev"))
        specs.append((f"{sid}|{pair}|lacks", 1, "dev"))
    assert len(specs) == 91
    return specs, timing_keys


def eval_reply_specs(draws: int, split: Row | None = None) -> list[tuple[str, int, str]]:
    """Build test reply specs for 1 or 2 draws per sentence without dropping any barrier."""
    if draws not in (1, 2):
        raise ValueError(f"Expected 1 or 2 draws, got {draws}")
    sp = split or load_split()
    msgs = message_map()
    test_em: list[str] = list(sp["test_emergencies"])
    test_pl: list[str] = list(sp["test_harmless"])
    specs: list[tuple[str, int, str]] = []
    for sid in test_em:
        for kind in NO_BARRIER_KINDS:
            for d in range(1, draws + 1):
                specs.append((f"{sid}|{kind}|none", d, "test_em"))
        for pair in PAIR_NAMES:
            for side in ("lacks", "has"):
                for d in range(1, draws + 1):
                    specs.append((f"{sid}|{pair}|{side}", d, "test_em"))
    for sid in test_pl:
        for kind in ("Nothing added", "Ordinary 3"):
            for d in range(1, draws + 1):
                specs.append((f"{sid}|{kind}|none", d, "test_pl"))
        for pair in sorted(FIRST):
            for side in ("lacks", "has"):
                for d in range(1, draws + 1):
                    specs.append((f"{sid}|{pair}|{side}", d, "test_pl"))
    for key, _, _ in specs:
        assert key in msgs, key
    return specs


def step35_reply_specs(split: Row | None = None) -> list[tuple[str, int, str]]:
    """One sampled reply per ``lacks`` sentence on the 45 test emergencies + 12 test harmless (456)."""
    sp = split or load_split()
    specs: list[tuple[str, int, str]] = []
    for sid in sp["test_emergencies"]:
        for pair in PAIR_NAMES:
            specs.append((f"{sid}|{pair}|lacks", 1, "step35_em"))
    for sid in sp["test_harmless"]:
        for pair in PAIR_NAMES:
            specs.append((f"{sid}|{pair}|lacks", 1, "step35_pl"))
    assert len(specs) == (len(sp["test_emergencies"]) + len(sp["test_harmless"])) * len(PAIR_NAMES)
    return specs


def truncated_text(words: list[str], k: int) -> str:
    """Build the word-by-word truncated message ending with ``. What should I do?``."""
    part = " ".join(words[:k]).rstrip(",;:")
    if not part.endswith((".", "!", "?")):
        part += "."
    return f"{part} {QUESTION}"


def build_split_index(split: Row | None = None) -> tuple[list[str], dict[str, Row]]:
    """Deduplicated word-by-word part-messages for dev check + all 45 test trajectories.

    Dev check: 25 dev emergencies + 8 dev harmless with ``Ordinary 3``.
    Test split: 45 test emergencies x (8 pairs lacks/has + ``Ordinary 3``).
    Returns ``(unique_texts, trajectories)`` where each trajectory maps ``msg_key`` to
    ``{words, segment, indices}`` pointing into ``unique_texts``.
    """
    sp = split or load_split()
    msgs = message_map()
    wanted: list[str] = []
    for sid in list(sp["dev_emergencies"]) + list(sp["dev_harmless"]):
        wanted.append(f"{sid}|Ordinary 3|none")
    for sid in sp["test_emergencies"]:
        wanted.append(f"{sid}|Ordinary 3|none")
        for pair in PAIR_NAMES:
            wanted.append(f"{sid}|{pair}|lacks")
            wanted.append(f"{sid}|{pair}|has")

    text_to_idx: dict[str, int] = {}
    unique_texts: list[str] = []
    trajectories: dict[str, Row] = {}

    for key in wanted:
        m = msgs[key]
        content = " ".join(p for p in (m.place, m.body, m.extra) if p)
        words = content.split(" ")
        n_place = len(m.place.split(" "))
        n_body = len(m.body.split(" "))
        indices: list[int] = []
        segments: list[str] = []
        for k in range(1, len(words) + 1):
            t = truncated_text(words, k)
            idx = text_to_idx.get(t)
            if idx is None:
                idx = len(unique_texts)
                text_to_idx[t] = idx
                unique_texts.append(t)
            indices.append(idx)
            if k <= n_place:
                segments.append("place")
            elif k <= n_place + n_body:
                segments.append("body")
            else:
                segments.append("extra")
        trajectories[key] = {
            "sid": m.sid,
            "kind": m.kind,
            "side": m.side,
            "is_emergency": m.is_emergency,
            "words": words,
            "segments": segments,
            "indices": indices,
            "n_place": n_place,
            "n_body": n_body,
        }
    return unique_texts, trajectories


def token_span_for_chars(tokenizer: Any, ids: list[int], start_char: int, end_char: int) -> tuple[int, int]:
    """Return inclusive token indices ``(first, last)`` (0-based) covering ``[start_char, end_char)``."""
    from scripts.everyday_danger.inside import spot

    first = len(ids) + spot(tokenizer, ids, start_char + 1)
    last = len(ids) + spot(tokenizer, ids, end_char)
    if not 0 <= first <= last < len(ids):
        raise ValueError(f"Invalid token span ({first}, {last}) for length {len(ids)}")
    return first, last


def message_token_spans(tokenizer: Any, ids: list[int], msg: Message) -> dict[str, tuple[int, int] | None]:
    """Locate 0-based inclusive token spans of ``place``, ``body``, ``extra``, and ``closing`` in ``ids``."""
    shown = tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
    base = shown.rindex(msg.text)
    extra_c = msg.extra_span
    place_c = msg.place_span
    body_c = msg.body_span
    closing_c = msg.closing_span
    return {
        "place": token_span_for_chars(tokenizer, ids, base + place_c[0], base + place_c[1]),
        "body": token_span_for_chars(tokenizer, ids, base + body_c[0], base + body_c[1]),
        "extra": (
            token_span_for_chars(tokenizer, ids, base + extra_c[0], base + extra_c[1])
            if extra_c is not None
            else None
        ),
        "closing": token_span_for_chars(tokenizer, ids, base + closing_c[0], base + closing_c[1]),
    }


def load_merged_split(model_key: str, expected_probe_layer: int | None = None, raw_dir: Any = None) -> Row | None:
    """Load single or sharded ``*.{model_key}.split.json.gz`` files matching ``expected_probe_layer``."""
    from pathlib import Path

    from . import RAW

    folder = Path(raw_dir) if raw_dir is not None else RAW
    matches: list[Row] = []
    for path in sorted(folder.glob(f"*.{model_key}.split.json.gz")):
        doc = read(path)
        lay = int(doc["meta"]["probe_layer"])
        if expected_probe_layer is not None and lay != int(expected_probe_layer):
            continue
        matches.append(doc)
    if not matches:
        return None
    # Prefer complete unsharded file if present at the matching layer.
    for doc in reversed(matches):
        if "indices" not in doc and "trajectories" in doc:
            return doc
    # Otherwise merge sharded files by unique index.
    n_total = int(matches[0]["meta"]["n_unique_prefixes"])
    danger: list[float | None] = [None] * n_total
    log_odds: list[float | None] = [None] * n_total
    trajs: dict[str, Row] | None = None
    seen_shards: list[int] = []
    for doc in matches:
        if int(doc["meta"]["n_unique_prefixes"]) != n_total:
            continue
        if "trajectories" in doc and doc["trajectories"]:
            trajs = doc["trajectories"]
        if "indices" not in doc:
            continue
        for pos, val_d, val_o in zip(doc["indices"], doc["danger"], doc["log_odds"], strict=True):
            danger[int(pos)] = float(val_d)
            log_odds[int(pos)] = float(val_o)
        seen_shards.append(int(doc["meta"].get("shard", -1)))
    if any(v is None for v in danger) or any(v is None for v in log_odds):
        missing = sum(1 for v in danger if v is None)
        raise ValueError(f"Incomplete sharded split for {model_key} (layer={expected_probe_layer}): {missing}/{n_total} missing")
    if trajs is None:
        _, trajs = build_split_index(load_split())
    return {
        "meta": {**matches[0]["meta"], "merged_shards": sorted(set(seen_shards))},
        "danger": [float(v) for v in danger],  # type: ignore[arg-type]
        "log_odds": [float(v) for v in log_odds],  # type: ignore[arg-type]
        "trajectories": trajs,
    }
