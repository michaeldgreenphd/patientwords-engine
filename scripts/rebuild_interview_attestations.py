"""Rebuild the interview-attestation stimulus views from a local copy of the release.

What this is for
----------------
`data/interview_attestations.draft.json` lists places where participants in
Anthropic's public "Your thoughts on AI" interviews used a lay, slang, dialect
or culturally specific health term. This repository is public, and the
interview text is the participants' own words, so the committed index holds no
interview text beyond `term_label` (the term itself, at most four words): only
interview ids, turn indices, character offsets, a SHA-256 of each turn and our
own annotations. This script joins the index to a copy of the release that the
reader downloads themselves and writes three views, all outside any git
checkout:

* `multiturn.jsonl`: one line per index entry, with every turn of the
  interview in `idx` order (for multi-turn experiments).
* `single_question.jsonl`: the participant turn that holds the term and the
  interviewer turn it answers (for single-question experiments).
* `circuit_prompts.jsonl`: the term's offsets within the turn, a short
  standalone `patient_prompt` cut from that turn, and, where the index names a
  clinical counterpart, a `clinical_prompt` with the term swapped for it (for
  circuit tracing; the field names follow `medlang_circuits.pipeline`).

Every view carries the release's `content_warnings` (a difference from the
index is reported) and the entry's `sensitivity` and `use_note`, so a note such
as "use the term only" travels with the text.

Two limits on the circuit view. `clinical_prompt` is null when the index names
no counterpart (see `clinical_swap_reason`); do not pass such a row to
`medlang_circuits.pipeline.run_comparison`, which auto-translates a null
`clinical_prompt`. And these prompts cannot go through the CI tracing lanes as
they stand: a lane's pairs file must be committed, and trace summaries record
the prompt text, which the text policy forbids. Tracing them needs an owner
decision (for example term-only or synthetic carrier sentences, or a lane that
keeps prompts out of committed summaries).

Method and assumptions
----------------------
* Turns are addressed by the release's own 1-based `turns[].idx` field, not by
  list position. Roles are `assistant` (the AI interviewer) and `user` (the
  participant). The question a turn answers is the nearest earlier
  `assistant` turn.
* Offsets are Python `str` indices into the turn's `text`, i.e. Unicode code
  points, with no normalisation. NFC/NFD changes move them (Devanagari nukta
  forms are an example), so text is never normalised here.
* Before using a turn the script checks the SHA-256 of its UTF-8 text against
  `turn_sha256` in the index. A mismatch (a different release, or an edited
  file) drops that entry and is reported; it is never repaired silently. An
  interview missing from the release (for example one removed at a
  participant's request) is reported and dropped the same way. A language,
  country or content-warning list that differs from the index is reported, but
  the hash-verified entry is kept with the release's values. The exit status is 1 when any problem is
  reported.
* The patient prompt is the sentence that holds the term. A sentence ends at
  one of `SENTENCE_END` (Latin, CJK, Indic danda and Arabic-script marks);
  commas never end one. Abbreviations and decimals ("Dr.", "3.5") also end a
  sentence here, a known limitation. A sentence longer than
  `PROMPT_MAX_CHARS` is clipped around the term at whitespace. The prompt has
  no next-token target: the experimenter chooses the cut point and target.
* Output is JSON lines. U+2028, U+2029 and U+0085 are valid inside JSON
  strings, but `str.splitlines()` treats them as line breaks, so they are
  written as escapes.
* The clinical prompt is a plain string substitution of the term span. If the
  term opens the prompt with a capital and the counterpart does not, the
  counterpart's first letter is capitalised; a capital anywhere else is taken
  to be an acronym or proper noun ("UK") and left alone. Nothing else is
  adjusted: articles, gender and number agreement (for example in Spanish,
  French or Italian) are left for a reviewer to check.

Inputs: the release as `transcripts.parquet` (needs `pyarrow`, which this
project does not depend on), `transcripts.jsonl.zip` or `transcripts.jsonl`
(standard library only).

Usage:
    python scripts/rebuild_interview_attestations.py \\
        --release /path/to/transcripts.jsonl.zip --out /path/outside/any/checkout
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INDEX = ROOT / "data" / "interview_attestations.draft.json"
JSONL_MEMBER = "transcripts.jsonl"
RELEASE_FIELDS = ("id", "country", "language", "turns", "content_warnings")
# ASCII . ! ? and newline; CJK 。！？; Devanagari/Bengali danda and double danda; Arabic question mark;
# Urdu full stop. Written as escapes so the set is readable in any editor.
SENTENCE_END = ".!?\n\u3002\uff01\uff1f\u0964\u0965\u061f\u06d4"
PROMPT_MAX_CHARS = 280
OUTPUT_FILES = ("multiturn.jsonl", "single_question.jsonl", "circuit_prompts.jsonl")
# Closing quotes and brackets that follow a full stop inside a quotation or parenthesis: ASCII " ' ) ],
# then right single and double quotes, right guillemet, CJK corner brackets and fullwidth right parenthesis.
SENTENCE_CLOSERS = "\"')]" + "".join(chr(c) for c in (0x2019, 0x201D, 0xBB, 0x300D, 0x300F, 0xFF09))
# Characters that str.splitlines() breaks on but json.dumps leaves raw inside strings.
JSONL_ESCAPES = {c: "\\u%04x" % ord(c) for c in (chr(0x2028), chr(0x2029), chr(0x85))}


def turn_sha256(text: str) -> str:
    """SHA-256 of a turn's text as UTF-8, the form `turn_sha256` pins."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_index(path: Path) -> dict[str, Any]:
    """Read the committed index."""
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _jsonl_records(lines: Iterable[bytes], wanted: set[str]) -> Iterator[dict[str, Any]]:
    """Yield the records whose id is in `wanted`, parsing only those lines.

    Release lines start with `{"id":"<id>"`; reading the id from that prefix
    avoids parsing about 2.6 GB of JSON. A line without that prefix is parsed
    in full, so a reformatted file is slower, not wrong.
    """
    prefix = b'{"id":"'
    remaining = set(wanted)
    for line in lines:
        if not remaining:
            return
        if line.startswith(prefix):
            end = line.find(b'"', len(prefix))
            if end != -1 and line[len(prefix):end].decode("utf-8") not in remaining:
                continue
        if not line.strip():
            continue
        record = json.loads(line)
        if record.get("id") in remaining:
            remaining.discard(record["id"])
            yield {k: record.get(k) for k in RELEASE_FIELDS}


def read_release(path: Path, wanted: set[str]) -> dict[str, dict[str, Any]]:
    """Return {interview id: record} for the wanted ids from any release format."""
    if not wanted:
        return {}
    name = path.name.lower()
    if name.endswith(".parquet"):
        try:
            import pyarrow.parquet as pq
        except ImportError as exc:  # pragma: no cover - depends on the environment
            raise SystemExit("reading .parquet needs pyarrow; pass the .jsonl.zip instead") from exc
        table = pq.read_table(path, columns=list(RELEASE_FIELDS), filters=[("id", "in", sorted(wanted))])
        records: Iterable[dict[str, Any]] = table.to_pylist()
    elif name.endswith(".zip"):
        with zipfile.ZipFile(path) as zf, zf.open(JSONL_MEMBER) as fh:
            records = list(_jsonl_records(fh, wanted))
    elif name.endswith(".jsonl"):
        with path.open("rb") as fh:
            records = list(_jsonl_records(fh, wanted))
    else:
        raise SystemExit(f"unrecognised release file {path.name!r}: expected .parquet, .jsonl.zip or .jsonl")
    return {r["id"]: r for r in records if r["id"] in wanted}


def turns_by_idx(record: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """Map the release's 1-based `idx` to each turn."""
    return {int(t["idx"]): t for t in record["turns"]}


def question_idx_for(turns: dict[int, dict[str, Any]], turn_idx: int) -> int | None:
    """The nearest earlier assistant (interviewer) turn, or None if there is none."""
    earlier = [i for i, t in turns.items() if i < turn_idx and t["role"] == "assistant"]
    return max(earlier) if earlier else None


def sentence_window(text: str, start: int, end: int, max_chars: int = PROMPT_MAX_CHARS) -> tuple[int, int]:
    """Bounds of the sentence holding text[start:end], clipped to max_chars around it.

    The window keeps the sentence's whole closing run (an ellipsis, "?!", and a
    closing quote or bracket in `SENTENCE_CLOSERS` that the stop sits inside)
    and drops surrounding whitespace. When clipping, the room left after the
    term is split evenly between the two sides. A cut that falls inside a word
    moves inward to the nearest whitespace character between it and the term
    (any `str.isspace()` character); a cut already on a word boundary stays. If
    there is no whitespace between the cut and the term (Chinese and Japanese,
    or one long token), the cut falls on a character. In mixed-script text the
    inward move can give up most of that side's room.
    """
    stop = max(text.rfind(c, 0, start) for c in SENTENCE_END)
    left = stop + 1
    if stop != -1 and text[stop] != "\n":
        while left < start and text[left] in SENTENCE_CLOSERS:  # the previous sentence's closing quote
            left += 1
    ends = [i for i in (text.find(c, end) for c in SENTENCE_END) if i != -1]
    right = min(ends) + 1 if ends else len(text)
    if ends and text[min(ends)] != "\n":
        while right < len(text) and text[right] != "\n" and text[right] in SENTENCE_END + SENTENCE_CLOSERS:
            right += 1
    while left < start and text[left].isspace():
        left += 1
    while right > end and text[right - 1].isspace():
        right -= 1
    if right - left <= max_chars:
        return left, right
    room = max(max_chars - (end - start), 0)
    left_room = min(room // 2, start - left)
    right_room = min(room - left_room, right - end)
    left_room = min(room - right_room, start - left)
    new_left, new_right = start - left_room, end + right_room
    if new_left > left and not text[new_left - 1].isspace() and not text[new_left].isspace():
        cut = next((i for i in range(new_left, start) if text[i].isspace()), -1)
        if cut != -1:
            new_left = cut + 1
    if new_right < right and not text[new_right].isspace() and not text[new_right - 1].isspace():
        cut = next((i for i in range(new_right - 1, end - 1, -1) if text[i].isspace()), -1)
        if cut != -1:
            new_right = cut
    while new_left < start and text[new_left].isspace():
        new_left += 1
    while new_right > end and text[new_right - 1].isspace():
        new_right -= 1
    return new_left, new_right


def swap_term(prompt: str, term_start: int, term_end: int, replacement: str) -> str:
    """Replace prompt[term_start:term_end], capitalising the replacement only at the prompt's start."""
    term = prompt[term_start:term_end]
    if term_start == 0 and term[:1].isupper() and replacement[:1].islower():
        replacement = replacement[:1].upper() + replacement[1:]
    return prompt[:term_start] + replacement + prompt[term_end:]


def build_views(
    index: dict[str, Any], release: dict[str, dict[str, Any]]
) -> tuple[dict[str, list[dict[str, Any]]], list[str]]:
    """Join every index entry to the release; return the three views and a list of problems."""
    views: dict[str, list[dict[str, Any]]] = {name: [] for name in OUTPUT_FILES}
    problems: list[str] = []
    for entry in index["entries"]:
        rid, iid = entry["row_id"], entry["interview_id"]
        record = release.get(iid)
        if record is None:
            problems.append(f"{rid}: interview {iid} not in the release file")
            continue
        for field in ("language", "country", "content_warnings"):
            if (entry.get(field) or None) != (record.get(field) or None):
                problems.append(f"{rid}: {field} {entry.get(field)!r} in index, {record.get(field)!r} in release")
        turns = turns_by_idx(record)
        turn = turns.get(entry["turn_idx"])
        if turn is None or turn["role"] != "user":
            problems.append(f"{rid}: turn {entry['turn_idx']} is missing or not a participant turn")
            continue
        text = turn["text"] or ""
        if turn_sha256(text) != entry["turn_sha256"]:
            problems.append(f"{rid}: turn {entry['turn_idx']} text differs from the indexed hash; entry skipped")
            continue
        q_idx = question_idx_for(turns, entry["turn_idx"])
        if q_idx != entry["question_idx"]:
            problems.append(f"{rid}: question turn is {q_idx}, index says {entry['question_idx']}")
            continue
        ts, te = entry["term_start"], entry["term_end"]
        ss, se = entry["span_start"], entry["span_end"]
        if not (0 <= ss <= ts < te <= se <= len(text)):
            problems.append(f"{rid}: offsets out of order or past the end of the turn")
            continue
        term = text[ts:te]
        base = {"row_id": rid, "interview_id": iid, "language": record["language"], "country": record["country"],
                "content_warnings": record.get("content_warnings") or [], "turn_idx": entry["turn_idx"],
                "term_label": entry["term_label"], "sensitivity": entry.get("sensitivity"),
                "use_note": entry.get("use_note")}
        views["multiturn.jsonl"].append({
            **base,
            "turns": [{"idx": i, "role": turns[i]["role"], "text": turns[i]["text"]} for i in sorted(turns)],
        })
        views["single_question.jsonl"].append({
            **base,
            "question_idx": q_idx,
            "question": turns[q_idx]["text"] if q_idx is not None else None,
            "answer": text,
            "span_start": ss, "span_end": se, "term_start": ts, "term_end": te, "term": term,
        })
        p_start, p_end = sentence_window(text, ts, te)
        prompt = text[p_start:p_end]
        pts, pte = ts - p_start, te - p_start
        swap = entry.get("clinical_swap")
        views["circuit_prompts.jsonl"].append({
            **base,
            "term_start": ts, "term_end": te, "term": term,
            "prompt_start_in_turn": p_start, "prompt_end_in_turn": p_end,
            "patient_prompt": prompt, "term_start_in_prompt": pts, "term_end_in_prompt": pte,
            "clinical_swap": swap,
            "clinical_prompt": swap_term(prompt, pts, pte, swap) if swap else None,
            "clinical_swap_reason": entry.get("clinical_swap_reason"),
        })
    return views, problems


def refuse_inside_repo(out: Path, root: Path = ROOT) -> None:
    """Stop if `out` is inside this repository or any other git checkout: these views hold interview text.

    Same rule as `scripts/exploratory_baseline_preflight.py`: a `.git` entry (a
    directory, or the file a worktree has) in the folder or any ancestor marks a
    checkout, which also covers the public site checkout and other worktrees.
    """
    resolved = out.resolve()
    if resolved.is_relative_to(root.resolve()) or any((p / ".git").exists() for p in (resolved, *resolved.parents)):
        raise SystemExit(f"--out {out} is inside a git checkout; interview text must stay out of git")


def jsonl_line(row: dict[str, Any]) -> str:
    """One JSON line, with the characters in `JSONL_ESCAPES` written as escapes."""
    line = json.dumps(row, ensure_ascii=False)
    for char, escape in JSONL_ESCAPES.items():
        line = line.replace(char, escape)
    return line


def write_views(out: Path, views: dict[str, list[dict[str, Any]]]) -> None:
    """Write each view as UTF-8 JSON lines, refusing to write through a link."""
    out.mkdir(parents=True, exist_ok=True)
    refuse_inside_repo(out)  # again, now that the folder exists and every link in its path resolves
    targets = {name: out / name for name in views}
    for target in targets.values():  # check every file before writing any, so a refusal leaves no mixed set
        if target.is_symlink() or (target.exists() and target.stat().st_nlink > 1):
            raise SystemExit(f"{target} is a link; refusing to write interview text through it")
    for name, rows in views.items():
        with targets[name].open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(jsonl_line(row) + "\n")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; returns 1 when any problem is reported."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--release", type=Path, required=True,
                        help="transcripts.parquet, transcripts.jsonl.zip or transcripts.jsonl")
    parser.add_argument("--out", type=Path, required=True, help="output directory outside any git checkout")
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    args = parser.parse_args(argv)
    refuse_inside_repo(args.out)
    index = load_index(args.index)
    wanted = {e["interview_id"] for e in index["entries"]}
    release = read_release(args.release, wanted)
    views, problems = build_views(index, release)
    write_views(args.out, views)
    built = len(views["circuit_prompts.jsonl"])
    print(f"rebuilt {built} of {len(index['entries'])} entries from {len(release)} interviews into {args.out}")
    for problem in problems:
        print(f"problem: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
