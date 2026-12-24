"""Exploratory causal design. Build aligned rows before a trace can execute."""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any

from . import DATA, Row, read
from .generate import pieces

RULES = DATA / "copy_rules.json"
SEND = {"2": "1", "3": "2", "23": "12"}


def writers(setting: str) -> list[str]:
    """At the layer-17 exit, the discarded blocks cannot reach the next pass."""
    kind, layer, turns, site, direction = setting.split(".")
    if kind != "bank" or layer != "6":
        raise ValueError("Expected a bank read")
    return [f"{k}.17.{SEND[turns]}.{site}.{direction}" for k in ("both", "blocks", "active")]


def identities(labels: list[tuple]) -> list[list[int]]:
    """Additional output comparisons for aligned transfers. No extra interventions."""
    lookup = {label: i for i, label in enumerate(labels)}
    left, right = [], []
    for i, (k, setting, arm) in enumerate(labels):
        if setting.startswith("bank."):
            peer = (k, writers(setting)[0], arm)
            if peer not in lookup:
                continue  # Ordinary runs predate the shared-batch diagnostic.
        elif setting.startswith("both.23.0.last.") and arm != "random":
            reverse = setting.endswith(".reverse")
            role = {"donor": int(reverse), "self": int(not reverse), "unrelated": 2, "different": 3}
            peer = (k, "base", role[arm])
        else:
            continue
        left.append(i)
        right.append(lookup[peer])
    return [left, right]


def cases_facts() -> dict[str, Row]:
    """The alternative country or animal fills the medical-donor role during calibration."""
    contrasts = read(RULES)["fact_controls"]
    out = {}
    for i, (text, old, new, answer, wanted) in enumerate(read(DATA / "facts.json")["prompts"], 1):
        terms = [new, old, *contrasts[int(i > 10)]]
        start = text.index(old)
        out[f"f{i:02d}"] = dict(prompts=[text.replace(old, t) for t in terms],
                                spans=[[start+1, start+len(t)] for t in terms], wanted=wanted, original=answer,
                                care=[wanted], other=[answer])
    return out


def grid(layers: list[int], kinds: list[str], positions: list[str], directions: list[str]) -> list[str]:
    """Canonical settings. Single and joint passes are compared at the same physical layer."""
    rules = read(RULES)
    result = []
    for kind in kinds:
        for layer in layers:
            if kind == "bank":
                if layer != 6:
                    continue
                subsets = ["2", "3", "23"]
            elif layer in rules["flanks"]:
                if kind not in ("active", "blocks", "both"):
                    continue
                subsets = ["0"]
            elif layer in rules["layers"]:
                subsets = ["2", "3", "23"] if kind == "message" else rules["subsets"]
            else:
                continue
            for passes in subsets:
                for site in positions:
                    for direction in directions:
                        result.append(f"{kind}.{layer}.{passes}.{site}.{direction}")
    return result


def settings(part: str, layer: int | None = None) -> list[str]:
    r = read(RULES)
    sites = r["positions"]
    directions = r["directions"]
    if part == "facts":
        return grid(r["layers"], ["active"], sites, ["forward"])
    if part == "flanks":
        return grid(r["flanks"], ["active", "blocks", "both"], sites, directions)
    if part == "bank":
        return grid([6], ["bank"], sites, directions)
    if part == "middle" and layer in r["layers"]:
        return grid([int(layer)], ["active", "blocks", "both", "message"], sites, directions)
    raise ValueError("Unrecognized scope")


def locate(tokenizer: Any, text: str, span: list[int]) -> tuple[list[int], list[int]]:
    """Use offsets in the original Unicode input, never decode a guessed token prefix."""
    ids = pieces(tokenizer, text)
    enc = tokenizer(text, return_offsets_mapping=True, add_special_tokens=False)
    if list(enc["input_ids"]) != ids:
        raise ValueError("Tokenizer mismatch")
    start, end = span
    if not 0 <= start < end <= len(text):
        raise ValueError("Invalid character interval")
    offsets = [i-len(ids) for i, (a, b) in enumerate(enc["offset_mapping"]) if a < end and b > start]
    if not offsets or offsets != list(range(offsets[0], offsets[-1]+1)):
        raise ValueError("Invalid token interval")
    return ids, offsets


def prepared(tokenizer: Any, case: Row) -> Row:
    pairs = [locate(tokenizer, text, span) for text, span in zip(case["prompts"], case["spans"], strict=True)]
    if len(pairs) != 4:
        raise ValueError("Expected intended, everyday, unrelated and other-urgent inputs")
    return dict(ids=[p[0] for p in pairs], phrase=[p[1] for p in pairs],
                pieces={t: pieces(tokenizer, t) for t in dict.fromkeys(case["care"] + case["other"])})


def design(data: dict[str, Row], tasks: list[tuple[str, str]], arms: list[str] | None = None,
           seed: int | None = None, track: bool = False, shared: dict[str, str] | None = None) -> Row:
    """Donor rows stay untouched. Compute matched random changes using the treated row at each site."""
    r = read(RULES)
    if arms is None:
        arms = r["arms"]
    if set(arms) - set(r["arms"]) or arms[0] != "donor" or len(arms) != len(set(arms)):
        raise ValueError("Invalid controls")
    shared = shared or {}
    if shared and (not set(shared) <= {k for k, _ in tasks} or any(
            not s.endswith(".phrase.forward") for _, s in tasks)):
        raise ValueError("Shared donor rows require a forward writing trial")
    baseline: dict[str, list[int]] = {}
    labels = []
    ids: list[list[int]] = []
    compare = []
    monitor: list[list[int]] = [[] for _ in range(5)]
    for key, _ in tasks:
        if key in baseline:
            continue
        baseline[key] = []
        for i, tokens in enumerate(data[key]["ids"]):
            if key in shared and i != 1:
                ref = shared[key]
                if (ref in shared or ref not in baseline or tokens != data[ref]["ids"][i]
                        or data[key]["phrase"][i] != data[ref]["phrase"][i]):
                    raise ValueError("Unequal shared sources")
                baseline[key].append(baseline[ref][i])
                continue
            baseline[key].append(len(ids))
            compare.append(len(ids))
            labels.append((key, "base", i))
            ids.append(tokens)
    sites: dict[tuple[str, int, int], list[list[int]]] = defaultdict(lambda: [[] for _ in range(8)])
    for key, setting in tasks:
        kind, number, passes, site, direction = setting.split(".")
        layer = int(number)
        if (direction not in r["directions"] or site not in r["positions"]
                or setting not in grid([layer], [kind], [site], [direction])
                or kind not in ("active", "blocks", "both", "message", "bank")):
            raise ValueError("Unknown copy")
        base = baseline[key]
        a, b = (0, 1) if direction == "forward" else (1, 0)
        treated = len(ids)
        for arm in arms:
            origin = {"donor": a, "self": b, "unrelated": 2, "different": 3, "random": a}[arm]
            row = len(ids)
            labels.append((key, setting, arm))
            compare.append(base[b])
            ids.append(ids[base[b]])
            if track:
                for at in ("phrase", "last"):
                    src, dst = ((data[key]["phrase"][i][-1] for i in (a, b)) if at == "phrase" else (-1, -1))
                    for col, v in enumerate((row, dst, base[b], base[a], src)):
                        monitor[col].append(v)
            pos = [-1] * 4 if site == "last" else [v[-1] for v in data[key]["phrase"]]
            if not all(-len(x) <= p < 0 for x, p in zip(data[key]["ids"], pos, strict=True)):
                raise ValueError("Position outside input")
            # The first six columns select true copies. The final two select rows
            # that need a random update of the treated row's size at that visit.
            for turn in passes:
                for component in (["active", "blocks"] if kind == "both" else [kind]):
                    selectors = sites[component, layer, int(turn)]
                    if arm == "random":
                        selectors[6].append(row)
                        selectors[7].append(pos[b])
                    else:
                        for col, v in enumerate((row, pos[b], base[origin], pos[origin])):
                            selectors[col].append(v)
                        if arm == "donor" and "random" in arms:
                            selectors[4].append(len(selectors[0])-1)
                            selectors[5].append(treated)
    if len(set(labels)) != len(labels) or not tasks:
        raise ValueError("Duplicate or empty design")
    for d, _, _, _, donor_idx, treated_rows, random_rows, _ in sites.values():
        if len(set(d + random_rows)) != len(d + random_rows) or len(random_rows) != len(donor_idx):
            raise ValueError("Unmatched random control")
        if [d[i] for i in donor_idx] != treated_rows:
            raise ValueError("Wrong treatment size reference")
    permutation = list(range(r["width"]))
    random.Random(r["seed"] if seed is None else seed).shuffle(permutation)
    return dict(ids=ids, labels=labels, compare=compare, sites=dict(sites), permutation=permutation,
                identities=identities(labels),
                monitor=monitor if track else None)
