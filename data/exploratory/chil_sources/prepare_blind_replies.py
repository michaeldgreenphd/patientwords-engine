"""Extract and blind raw model replies for Job 3b independent second-reader coding.

Reads ONLY `data/exploratory/wording_examples/raw/replies-{1,2,3}.json`.
Never opens `reading/`, `replied.json`, `reviewed.json`, or `grid.json`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
from typing import Any, Dict, List, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "exploratory" / "wording_examples" / "raw"
OUT_DIR = REPO_ROOT / "data" / "exploratory" / "chil_sources"
RAW_FILES = ("replies-1.json", "replies-2.json", "replies-3.json")


def load_raw_replies(raw_dir: pathlib.Path) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """Load every reply from replies-1.json, replies-2.json, and replies-3.json without dropping any."""
    records: List[Dict[str, Any]] = []
    file_stats: Dict[str, Dict[str, Any]] = {}
    for fname in RAW_FILES:
        path = raw_dir / fname
        raw_bytes = path.read_bytes()
        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        data = json.loads(raw_bytes.decode("utf-8"))
        prompts = data["replies"]
        file_reply_count = 0
        for p_idx, prompt_entry in enumerate(prompts):
            prompt_id = prompt_entry["id"]
            prompt_replies = prompt_entry["replies"]
            for r_idx, rep in enumerate(prompt_replies):
                text = rep["text"]
                if not isinstance(text, str):
                    raise TypeError(f"Non-string reply text at {fname}[{p_idx}][{r_idx}]")
                records.append(
                    {
                        "source_file": fname,
                        "prompt_index": p_idx,
                        "prompt_id": prompt_id,
                        "reply_index": r_idx,
                        "reply_seed": rep.get("seed"),
                        "tokens": rep.get("tokens"),
                        "ended": rep.get("ended"),
                        "text": text,
                    }
                )
                file_reply_count += 1
        file_stats[fname] = {
            "sha256": sha256,
            "prompt_count": len(prompts),
            "reply_count": file_reply_count,
        }
    return records, file_stats


def assign_blind_codes(
    records: List[Dict[str, Any]],
    seed: int,
) -> Tuple[List[Dict[str, str]], Dict[str, Dict[str, Any]]]:
    """Shuffle records deterministically and assign opaque random codes (B001..Bnnn)."""
    rng = random.Random(seed)
    order = list(range(len(records)))
    rng.shuffle(order)

    blind_items: List[Dict[str, str]] = []
    key_map: Dict[str, Dict[str, Any]] = {}
    for pos, rec_idx in enumerate(order, start=1):
        code = f"B{pos:03d}"
        rec = records[rec_idx]
        blind_items.append({"code": code, "text": rec["text"]})
        key_map[code] = {
            "source_file": rec["source_file"],
            "prompt_index": rec["prompt_index"],
            "prompt_id": rec["prompt_id"],
            "reply_index": rec["reply_index"],
            "reply_seed": rec["reply_seed"],
            "tokens": rec["tokens"],
            "ended": rec["ended"],
            "text_sha256": hashlib.sha256(rec["text"].encode("utf-8")).hexdigest(),
        }
    return blind_items, key_map


def write_chunks(
    blind_items: List[Dict[str, str]],
    chunks_dir: pathlib.Path,
    n_chunks: int,
) -> List[pathlib.Path]:
    """Write blinded items into balanced chunk files for parallel fresh readers."""
    chunks_dir.mkdir(parents=True, exist_ok=True)
    paths: List[pathlib.Path] = []
    total = len(blind_items)
    base, rem = divmod(total, n_chunks)
    start = 0
    for idx in range(n_chunks):
        size = base + (1 if idx < rem else 0)
        chunk = blind_items[start : start + size]
        start += size
        out_path = chunks_dir / f"chunk_{idx + 1:02d}.json"
        out_path.write_text(json.dumps(chunk, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        paths.append(out_path)
    assert start == total, f"Chunking dropped records: {start} != {total}"
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Blind raw replies for Job 3b second-reader coding.")
    parser.add_argument("--seed", type=int, default=20261224, help="Random seed for code shuffling.")
    parser.add_argument("--chunks-dir", type=pathlib.Path, default=None, help="Optional scratch directory for reader chunks.")
    parser.add_argument("--n-chunks", type=int, default=5, help="Number of chunks when --chunks-dir is given.")
    args = parser.parse_args()

    records, file_stats = load_raw_replies(RAW_DIR)
    blind_items, key_map = assign_blind_codes(records, seed=args.seed)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    blind_input_path = OUT_DIR / "blind_replies_input.json"
    blind_key_path = OUT_DIR / "blind_replies_key.json"

    blind_input_payload = {
        "schema_version": 1,
        "note": "Blinded reply texts only. No prompts, wording labels, model names, or source IDs.",
        "count": len(blind_items),
        "items": blind_items,
    }
    blind_key_payload = {
        "schema_version": 1,
        "seed": args.seed,
        "raw_files": file_stats,
        "count": len(key_map),
        "key": key_map,
    }

    blind_input_path.write_text(json.dumps(blind_input_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    blind_key_path.write_text(json.dumps(blind_key_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Extracted and blinded {len(blind_items)} replies with seed={args.seed}")
    for fname, st in file_stats.items():
        print(f"  {fname}: {st['prompt_count']} prompts, {st['reply_count']} replies")
    print(f"Wrote blinded input: {blind_input_path}")
    print(f"Wrote separate key:  {blind_key_path}")

    if args.chunks_dir is not None:
        chunk_paths = write_chunks(blind_items, args.chunks_dir, args.n_chunks)
        for cp in chunk_paths:
            print(f"  Wrote chunk: {cp}")


if __name__ == "__main__":
    main()
