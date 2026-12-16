"""Read the exploratory hosted lens artifact without treating a missing rank as zero."""

from __future__ import annotations

import argparse
import gzip
import json
import zipfile
from collections import defaultdict
from pathlib import Path

from scripts.jlens_readout import _layer_entries_from_results

from .. import MODEL, Row
from ..readout import compact
from . import CONTROLS, ROOT, bank, digest, inputs, load, prompts, sync, table
from .screen import eligible

PAIRS = ROOT / "lens_pairs.json"
OUT = ROOT / "stage2_lens.csv"
FIELDS = ("status run commit artifact_sha256 model case arm pair layer choices "
          "rank1 prob1 rank2 prob2 rank3 prob3 rank4 prob4 leader cpu_leader class loss").split()


def pairs(screen: list[Row]) -> list[Row]:
    """Do not select a second cohort from the fresh outcome or clinical lens."""
    found = eligible(screen)
    if not found:
        return []
    groups = bank()
    result = []
    for cid in [*found, *CONTROLS]:
        for key, text in prompts(groups[cid]).items():
            if key != "clinical":
                result.append(dict(status="exploratory", case=cid, arm=key,
                                   top_prompt=groups[cid]["clinical"], bottom_prompt=text,
                                   target_clinical_token=inputs()["readout"]["tokens"][0]))
    return result


def pair_file(check: bool) -> None:
    entries = pairs(load("stage1"))
    if not entries:
        raise ValueError("No eligible comparison")
    sync(PAIRS, json.dumps(entries, ensure_ascii=False, indent=2) + "\n", check)


def classify(leading: list[str], final: str, group: list[str]) -> tuple[str, int | str]:
    if len(leading) != 26 or not all(leading) or not final:
        raise ValueError("Missing profile")
    active = [i for i, w in enumerate(leading) if w in group]
    if final in group:
        return "held", ""
    if not active:
        return "never formed", ""
    loss = active[-1] + 1
    return "formed then lost", loss if loss < len(leading) else "output"


def extract(raw: Row, targets: list[str], final: str) -> list[Row]:
    lens = "JACOBIAN_LENS"
    meta = raw["meta"]
    if (meta["model"] != MODEL or meta["top_n"] != 8 or
            meta["layers_by_type"][lens] != list(range(26)) or meta["num_completion_tokens"] != 0):
        raise ValueError("Wrong hosted model or layer grid")
    position = raw["tokens"][-1]
    result, = [s for s in position["results"] if s["type"] == lens]
    layers = list(_layer_entries_from_results(position, raw, lens))
    scores = result["top_probs"]
    if len(layers) != 26 or len(scores) != len(layers):
        raise ValueError("Incomplete hosted layer profile")
    label, loss = classify([t[0] for _, t in layers], final, targets[:3])
    output = []
    for (layer, words), ps in zip(layers, scores, strict=True):
        if len(words) != 8 or len(ps) != 8 or any(not 0 <= p <= 1 for p in ps):
            raise ValueError("Incomplete layer probabilities")
        row = dict(layer=layer, choices=compact(list(zip(words, ps))), leader=words[0], cpu_leader=final,
                   loss=loss, **{"class": label})
        for i, key in enumerate(targets, 1):
            rank = words.index(key) + 1 if key in words else None
            row[f"rank{i}"] = rank if rank else ">8"
            row[f"prob{i}"] = ps[rank-1] if rank else ""
        output.append(row)
    return output


def check_prompt(raw: Row, row: Row) -> None:
    """Require the saved hosted token stream itself to match the unmodified CPU prompt."""
    tokens = raw["tokens"]
    n = int(row["length"])
    if (not tokens or len(tokens) != n or raw["done"]["seq_len"] != n or raw["meta"]["prompt_len"] != n
            or not raw["meta"]["prepend_bos"] or tokens[0]["token"] != "<bos>"
            or tokens[-1]["position"] != n-1 or any(t["is_generated"] for t in tokens)
            or "".join(t["token"] for t in tokens[1:]) != row["prompt"]):
        raise ValueError("Hosted tokens do not reconstruct the CPU input")


def process(path: Path, run: str, commit: str, sha: str) -> list[Row]:
    pair_file(True)
    if digest(path) != sha:
        raise ValueError("Unverified archive")
    screen = load("stage1")
    measured = {(r["case"], r["arm"]): r for r in screen}
    targets = inputs()["readout"]["tokens"]
    output = []
    entries = pairs(screen)
    with zipfile.ZipFile(path) as archive:
        name, = [n for n in archive.namelist() if Path(n).name.startswith("jlens_summary.part_")]
        summary = json.loads(archive.read(name))
        if summary["graph_model"] != MODEL or summary["lens_type"] != "JACOBIAN_LENS":
            raise ValueError("Unexpected hosted run")
        for result in summary["results"]:
            index = result["index"]
            entry = entries[index-1]
            if index < 1 or result["prompts"] != dict(clinical=entry["top_prompt"], patient=entry["bottom_prompt"]):
                raise ValueError("Hosted prompts disagree with the frozen set")
            for arm, side in (("clinical", "clinical"), (entry["arm"], "patient")):
                file, = [n for n in archive.namelist() if n.endswith(f"pair_{index:03d}_{side}.json.gz")]
                raw = json.loads(gzip.decompress(archive.read(file)))
                info = dict(status="exploratory", run=run, commit=commit, artifact_sha256=sha,
                            model=MODEL, case=entry["case"], arm=arm, pair=index)
                reference = measured[entry["case"], arm]
                check_prompt(raw, reference)
                output.extend(dict(**info, **row) for row in extract(raw, targets, reference["leader"]))
    return output


def verified(rows: list[Row], screen: list[Row]) -> dict[tuple[str, str], Row]:
    """Verify all positions. Give the clinical sentence just one vote even if read for several pairs."""
    planned = pairs(screen)
    leaders = {(r["case"], r["arm"]): r["leader"] for r in screen}
    targets = inputs()["readout"]["tokens"]
    groups: dict[tuple[int, str], list[Row]] = defaultdict(list)
    for r in rows:
        i = int(r["pair"])
        if not 1 <= i <= len(planned) or r["case"] != planned[i-1]["case"] or r["model"] != MODEL:
            raise ValueError("Wrong comparison, sentence or hosted model")
        if (r["arm"] not in ("clinical", planned[i-1]["arm"]) or r["status"] != "exploratory"
                or r["cpu_leader"] != leaders[r["case"], r["arm"]] or not r["run"].isdigit()
                or len(r["commit"]) != 40 or len(r["artifact_sha256"]) != 64):
            raise ValueError("Unverified profile provenance")
        groups[i, r["arm"]].append(r)
    expected = {(i, side) for i, p in enumerate(planned, 1) for side in ("clinical", p["arm"])}
    if groups.keys() != expected:
        raise ValueError("Missing hosted pair or side")
    answer = {}
    for (_, arm), profile in groups.items():
        key = profile[0]["case"], arm
        if [int(r["layer"]) for r in profile] != list(range(26)):
            raise ValueError("Layer profile incomplete or repeated")
        label, loss = classify([r["leader"] for r in profile], leaders[key], targets[:3])
        for row in profile:
            values = json.loads(row["choices"])
            tokens = [w for w, _ in values]
            probs = [p for _, p in values]
            if (len(values) != 8 or len(set(tokens)) != 8 or row["leader"] != tokens[0] or row["class"] != label
                    or row["loss"] != str(loss) or any(not 0 <= p <= 1 for p in probs)
                    or sum(probs) > 1.0005 or probs != sorted(probs, reverse=True)):
                raise ValueError("Inconsistent lens classification")
            for i, word in enumerate(targets, 1):
                j = tokens.index(word) if word in tokens else None
                position = ">8" if j is None else str(j+1)
                mass = "" if j is None else str(values[j][1])
                if row[f"rank{i}"] != position or row[f"prob{i}"] != mass:
                    raise ValueError("Wrong token or rank")
        representative = dict(label=label, loss=loss, last=profile[-1]["leader"],
                              differs=profile[-1]["leader"] != leaders[key])
        if key in answer and answer[key] != representative:
            # An inconsistent repeated profile cannot establish a trajectory.
            answer[key] = dict(label="inconsistent", loss="", last="", differs=None)
        else:
            answer[key] = representative
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--artifact", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--run")
    parser.add_argument("--commit")
    args = parser.parse_args()
    if args.prepare:
        pair_file(False)
    else:
        measurements = process(args.artifact, args.run, args.commit, args.sha256)
        sync(OUT, table(FIELDS, measurements), OUT.exists())
        verified(load("stage2_lens"), load("stage1"))
